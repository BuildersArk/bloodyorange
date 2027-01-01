"""bloodyorange: did porting this to Blood pay off?  Needs Python 3.9+ and Docker, nothing else."""
import argparse, collections, functools, itertools, json, math, os, platform, random, re, secrets, shlex, shutil, statistics, subprocess, sys, tempfile, threading, time, webbrowser
from pathlib import Path

from . import __version__, ui
from .report import LABEL, verdicts, write_reports

NAME = "bloodyorange"
BLOOD_VERSION = "0.0.30"
HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "docker").is_dir() else HERE.parent  # installed copy, or the project folder
RUN_AS = f"python {NAME}.py" if sys.argv[0].endswith(".py") else NAME
MAX_RESULT = 32 << 20  # far more than an honest run sends back
IMAGE = f"{NAME}:{BLOOD_VERSION}-r1"  # raise the last number whenever docker/ changes
LANGS = {".blood": "blood", ".rs": "rust", ".py": "python", ".js": "node", ".mjs": "node"}
EXAMPLES = ROOT / "examples"  # every folder in here with a .blood file is a demo
ABOUT = "about.txt"


def die(msg):
    ui.error(msg)
    sys.exit(1)


@functools.lru_cache(None)
def docker_program():
    """Docker's full path, from PATH only. Windows would otherwise run a docker.exe planted in the current folder."""
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        f = os.path.join(folder.strip('"'), "docker.exe" if os.name == "nt" else "docker")
        if os.path.isabs(f) and os.path.isfile(f) and os.access(f, os.X_OK):
            return f
    die("Docker is not installed or not on PATH. Get it from https://docs.docker.com/get-docker/")


def docker(*args, quiet=True, check=True):
    p = subprocess.run([docker_program(), *args], text=True, encoding="utf-8", errors="replace",
                       stdout=subprocess.PIPE if quiet else None, stderr=subprocess.STDOUT if quiet else None)
    if check and p.returncode:
        die(f"docker {args[0]} failed\n{p.stdout or ''}")
    return p


def docker_cpus():
    """How many CPUs Docker has. Stops with a plain message when Docker can't run this tool."""
    p = docker("info", "-f", "{{.NCPU}} {{.Architecture}} {{.OSType}}", check=False)
    found = [line.split() for line in p.stdout.splitlines() if line[:1].isdigit() and len(line.split()) == 3]
    if p.returncode or not found or found[-1][0] == "0":
        die("Docker isn't running. Start Docker, wait until it's ready, then try again.")
    cpus, arch, system = found[-1]
    if arch not in ("x86_64", "amd64", "aarch64", "arm64"):
        die(f"this needs a 64-bit Intel, AMD or Arm machine, and Docker here runs on {arch}.")
    if system != "linux":
        die("Docker is set to Windows containers. Switch it to Linux containers, then try again.")
    return int(cpus)


def cpu_name():
    """Arm Linux doesn't say which chip it runs on, so ask the host. Macs know theirs by name."""
    try:
        if platform.system() == "Darwin":
            return subprocess.run(["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip() or "Mac"
    except OSError:
        pass
    return platform.processor() or f"{platform.machine()} CPU"


def job_folder():
    """A folder for Docker to read, inside one that other people on this computer can't open. On a Mac it goes under the home folder, which every Docker app there can share."""
    parent = None
    if platform.system() == "Darwin":
        parent = data_folder()
        parent.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix=f"{NAME}-", dir=parent)) / "job"
    (job / "src").mkdir(parents=True)
    return job


def data_folder():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / NAME


def clean():
    """Removes what the tool keeps on this machine: its Docker images and the generated example inputs."""
    docker_cpus()
    images = docker("image", "ls", "--format", "{{.Repository}}:{{.Tag}}", "--filter", f"reference={NAME}").stdout.split()
    if images:
        docker("image", "rm", *images)
    inputs = list(data_folder().glob("*-v1.txt")) if data_folder().is_dir() else []
    for f in inputs:
        f.unlink()
    if inputs and not any(data_folder().iterdir()):
        data_folder().rmdir()
    ui.info(f"Removed {len(images)} Docker image(s) and {len(inputs)} example input file(s).")
    ui.info("Your reports are untouched. They are in the results folder wherever you ran a race.")


def ensure_image(rebuild=False):
    if rebuild or docker("image", "inspect", IMAGE, check=False).returncode:
        ui.info(f"Building {IMAGE}. This is the only step that goes online, and it happens once.")
        docker("build", "-t", IMAGE, "--build-arg", f"BLOOD_VERSION={BLOOD_VERSION}",
               str(ROOT / "docker"), quiet=False)


def container(mode, job, volume, on_event, *limits):
    """Untrusted code runs here. No network, non-root, no capabilities, read-only system, and the
    only host folder it can see is a read-only copy of the files being compared."""
    p = subprocess.Popen(
        [docker_program(), "run", "--rm", "--name", f"{volume}-{mode}", "--pull", "never", "--network", "none", "--cap-drop", "ALL",
         "--security-opt", "no-new-privileges", "--read-only", "--init", "--pids-limit", "512",
         "--ulimit", "fsize=1073741824", "--ulimit", "core=0", *limits,
         *(["-v", f"{job}:/job:ro,Z"] if os.path.exists("/sys/fs/selinux/enforce") else ["--mount", f"type=bind,src={job},dst=/job,readonly"]),
         "--mount", f"type=volume,src={volume},dst=/out" + ("" if mode == "build" else ",readonly"),
         "-v", "/work", "-v", "/home/bench", "--tmpfs", "/tmp:size=256m", IMAGE,
         "python3", "/opt/runner.py", mode],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    out, log = [], collections.deque(maxlen=200)

    def read():
        out.append(p.stdout.read(MAX_RESULT + 1))
        if len(out[0]) > MAX_RESULT:
            docker("rm", "-f", f"{volume}-{mode}", check=False)
    reader = threading.Thread(target=read)
    reader.start()
    try:
        for line in iter(lambda: p.stderr.readline(1 << 16), ""):
            if line.startswith("@@"):
                try:
                    on_event(json.loads(line[2:]))
                except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
                    pass  # only a progress message, so a damaged one is skipped
            else:
                log.append(line)
        p.wait()
    except BaseException:  # Ctrl-C: do not leave a container running
        docker("rm", "-f", f"{volume}-{mode}", check=False)
        raise
    finally:
        reader.join()
    if p.returncode:
        why = "\nThe container ran out of memory; try a larger --memory." if p.returncode == 137 else ""
        die(f"the {mode} container failed (exit {p.returncode}){why}\n{''.join(log)[-3000:]}")
    try:
        return json.loads(out[0])
    except (ValueError, RecursionError):
        return None  # checked() explains


def share(path, data):
    path.write_text(json.dumps(data))
    path.chmod(0o644)


def checked(mode, res, programs, runs=0):
    """A hostile program could write into the runner's output, so nothing from the container is trusted:
    only the expected fields, types and characters get through to the terminal, the reports and the maths."""
    text = lambda v: tidy(v)[:200] if isinstance(v, str) else None
    def number(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 < v < 1e15:
            raise ValueError("bad number")
        return v
    def sha(v):
        if not re.fullmatch("[0-9a-f]{64}", v):
            raise ValueError("bad digest")
        return v
    try:
        ids = [p["id"] for p in programs]
        if mode == "build":
            return {i: {"ok": res[i]["ok"] is True, "log": str(res[i]["log"])[-6000:], "flags": text(res[i]["flags"]),
                        "size": number(res[i]["size"]) if res[i]["ok"] is True else None} for i in ids}
        if mode == "wasm":
            return {i: {"error": text(r["error"])} if "error" in r else
                    {"size": number(r["size"]), "gzip": number(r["gzip"]), "digest": sha(r["digest"])}
                    for i, r in res.items() if i in ids}
        errors = {i: str(e)[-6000:] for i, e in res["errors"].items() if i in ids}
        good = [i for i in ids if i not in errors]
        if any(len(res["runs"][i]) != runs or not res["digests"][i] for i in good):
            raise ValueError("missing rounds")
        return {"errors": errors, "digests": {i: [sha(x) for x in res["digests"][i]] for i in good},
                "runs": {i: [{"wall_ms": number(r["wall_ms"]), "cpu_ms": max(0.001, float(r["cpu_ms"])), "rss_kib": number(r["rss_kib"])}
                             for r in res["runs"][i]] for i in good},
                "versions": {k: text(res["versions"][k]) or "unknown" for k in ("blood", "rust", "python", "node")},
                "host": {"cpu": text(res["host"]["cpu"]), "kernel": text(res["host"]["kernel"]), "arch": text(res["host"]["arch"])}}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
        die("the results came back damaged. One of the programs may be interfering with the measurement.")


def ratios(rival, blood):
    """Per-round rival/Blood ratios: both sides of each ratio ran moments apart."""
    r = sorted(a["wall_ms"] / b["wall_ms"] for a, b in zip(rival, blood))
    q = statistics.quantiles(r, n=10, method="inclusive")
    return {"median": statistics.median(r), "p10": q[0], "p90": q[8]}


def count_lines(path):
    with open(path, "rb") as f:
        return sum(1 for line in f if line.strip())


def run(files, input_path, title, command, about, runs, warmup, memory, cpu, timeout, wasm=True):
    programs = []
    for f in files:
        f = Path(f)
        if not f.is_file():
            die(f"no such file: {f}")
        if f.suffix not in LANGS:
            die(f"{f.name}: unsupported type (use {', '.join(LANGS)})")
        programs.append({"id": f"p{len(programs)}", "lang": LANGS[f.suffix], "source": f})
    if [p["lang"] for p in programs].count("blood") != 1 or len(programs) < 2:
        die("pass exactly one .blood file and at least one other program")
    if len({p["lang"] for p in programs}) != len(programs):
        die("pass at most one program per language")
    if not Path(input_path).is_file():
        die(f"no such input file: {input_path}")
    cpus = docker_cpus()
    cpu = min(2, cpus - 1) if cpu is None else cpu
    if not 0 <= cpu < cpus:
        die(f"--cpu {cpu} doesn't exist here. Docker has CPUs 0 to {cpus - 1}.")
    build_limits = "--memory", "3g", "--cpus", str(min(4, cpus))
    ensure_image()
    names = {p["id"]: LABEL[p["lang"]] for p in programs}

    job = job_folder()
    volume = f"{NAME}-{secrets.token_hex(6)}"
    try:
        for p in programs:
            p["file"] = p["id"] + p["source"].suffix
            shutil.copyfile(p["source"], job / "src" / p["file"])
            p["lines"] = count_lines(job / "src" / p["file"])
        shutil.copyfile(input_path, job / "input")
        input_lines = count_lines(job / "input")
        spec = {"programs": [{k: p[k] for k in ("id", "lang", "file")} for p in programs]}
        (job / "build.json").write_text(json.dumps(spec))
        for f in (job, *job.rglob("*")):
            f.chmod(0o755 if f.is_dir() else 0o644)  # the container's user is not this user

        ui.title(f"{title}: {about}" if about else title)
        docker("volume", "create", volume)
        with ui.step("Squeezing sources into binaries") as show:
            built = container("build", job, volume, lambda e: show(f"now {names[e['now']]}"),
                              *build_limits)
        built = checked("build", built, programs)
        for p in programs:
            if not built[p["id"]]["ok"]:
                die(f"{p['source'].name} did not compile:\n{built[p['id']]['log']}")

        spec.update(runs=runs, warmup=warmup, timeout=timeout)
        for p in spec["programs"]:
            p["path"] = f"/out/{p['id']}.bin" if p["lang"] in ("blood", "rust") else f"/out/{p['file']}"
        share(job / "bench.json", spec)
        with ui.step(f"Racing {len(programs)} programs, {runs} rounds, same CPU, {memory} each") as show:
            res = container("bench", job, volume, ui.race(show, names, runs, warmup), "--memory", memory, "--memory-swap", memory,
                            "--cpuset-cpus", str(cpu))
        res = checked("bench", res, programs, runs)
        small = {}
        if wasm and not res["errors"]:
            share(job / "wasm.json", spec)
            with ui.step("Shrinking to WebAssembly"):
                small = container("wasm", job, volume, lambda e: None, *build_limits)
            small = checked("wasm", small, programs)
    finally:
        shutil.rmtree(job.parent, ignore_errors=True)
        docker("volume", "rm", "-f", volume, check=False)

    for p in programs:
        if p["id"] in res["errors"]:
            die(f"{p['source'].name} failed while running: {res['errors'][p['id']]}")
    seen = {p["source"].name: res["digests"][p["id"]] for p in programs}
    if len({d for ds in seen.values() for d in ds}) != 1:
        die("outputs differ, so there is no fair comparison. Output SHA-256 by program:\n" +
            "\n".join(f"  {n}: {', '.join(x[:16] for x in d)}" for n, d in seen.items()))

    for w in small.values():
        if "digest" in w and w["digest"] not in next(iter(seen.values())):
            w.clear()
            w["error"] = "gave a different answer as WebAssembly"

    blood = next(p for p in programs if p["lang"] == "blood")
    rows = []
    for p in programs:
        rs, compiled = res["runs"][p["id"]], p["lang"] in ("blood", "rust")
        wall = [r["wall_ms"] for r in rs]
        w = small.get(p["id"], {})
        rows.append({
            "lang": p["lang"], "file": tidy(p["source"].name), "lines": p["lines"],
            "wall_ms": statistics.median(wall), "wall_min": min(wall), "wall_max": max(wall),
            "cpu_ms": statistics.median(r["cpu_ms"] for r in rs),
            "rss_mib": max(r["rss_kib"] for r in rs) / 1024,
            "binary_kib": built[p["id"]]["size"] / 1024 if compiled else None,
            "wasm_kib": w["size"] / 1024 if "size" in w else None, "wasm_gzip_kib": w["gzip"] / 1024 if "size" in w else None,
            "wasm_error": w.get("error"),
            "flags": built[p["id"]]["flags"],
            "vs_blood": None if p is blood else ratios(rs, res["runs"][blood["id"]]),
            "samples": rs,
        })
    res["host"]["cpu"] = tidy(cpu_name()) if platform.system() == "Darwin" else res["host"]["cpu"] or tidy(cpu_name())
    rows.sort(key=lambda r: r["wall_ms"])
    others = docker("ps", "-q").stdout.split()
    data = {
        "tool": NAME, "title": title, "about": about, "when": time.strftime("%Y-%m-%d %H:%M"), "rows": rows,
        "runs": runs, "warmup": warmup, "memory": memory, "cpu_index": cpu,
        "input_file": tidy(Path(input_path).name), "input_lines": input_lines,
        "input_mib": Path(input_path).stat().st_size / 2**20,
        "timeout": timeout,
        "output_sha256": next(iter(seen.values()))[0], "host": res["host"],
        "host_os": {"Darwin": "macOS"}.get(platform.system(), platform.system()), "versions": res["versions"], "other_containers": len(others),
        "image": docker("image", "inspect", "-f", "{{.Id}}", IMAGE).stdout.strip(),
        "command": command,
    }
    slug = title.lower().strip().replace(" ", "-")
    slug = "".join(c for c in slug if c.isalnum() or c in "-_") or "benchmark"
    out = Path.cwd() / "results" / f"{slug}-{time.strftime('%Y%m%d-%H%M%S')}"
    out.mkdir(parents=True, exist_ok=True)
    write_reports(data, out)
    ui.results(data, verdicts(data), out)
    return out / "report.html"


def make_input(name):
    """Seeded example data, kept out of the project folder. Same bytes on every machine."""
    base = data_folder()
    path = base / f"{name}-v1.txt"
    if path.exists():
        return path
    base.mkdir(parents=True, exist_ok=True)
    r = random.Random(42)
    if name == "search":
        vocab = ["".join(r.choices("etaoinshrdlucmfwyp", k=r.randint(3, 11))) for _ in range(20000)]
        cum = list(itertools.accumulate(1 / (i + 8) for i in range(len(vocab))))
        lines = (["200"] + [" ".join(r.sample(vocab[20:2000], 3)) for _ in range(200)] +
                 [" ".join(r.choices(vocab, cum_weights=cum, k=r.randint(20, 80))) for _ in range(20000)])
    elif name == "routes":
        side = 150  # a street grid with uneven speeds, some closed streets and a few long shortcuts
        place = lambda x, y: y * side + x
        roads = [(place(x, y), place(x + dx, y + dy), r.randint(20, 200)) for y in range(side) for x in range(side)
                 for dx, dy in ((1, 0), (0, 1)) if x + dx < side and y + dy < side and r.random() > 0.08]
        roads += [(r.randrange(side * side), r.randrange(side * side), r.randint(1500, 4000)) for _ in range(300)]
        trips = [(r.randrange(side * side), r.randrange(side * side)) for _ in range(20)]
        lines = ([f"{side * side} {len(roads)} {len(trips)}"] + ["%d %d %d" % e for e in roads] +
                 ["%d %d" % t for t in trips])
    elif name == "latency":
        ends = [(m, f"/api/v2/{thing}{tail}", r.randint(800, 60000)) for thing in
                ("users", "orders", "carts", "products", "search", "payments", "invoices", "sessions")
                for m, tail in (("GET", ""), ("GET", "/:id"), ("POST", ""), ("DELETE", "/:id"))]
        lines = (f"2026-12-30T10:{i // 6000 % 60:02}:{i // 100 % 60:02}Z {m} {path} "
                 f"{r.choice([200] * 40 + [404, 500, 503])} {int(r.lognormvariate(0, 0.6) * base)}"
                 for i in range(400000) for m, path, base in [r.choice(ends)])
    elif name == "wordcount":
        vocab = ["".join(r.choices("etaoinshrdlucmfwyp", k=r.randint(2, 11))) for _ in range(50000)]
        cum = list(itertools.accumulate(1 / (i + 5) for i in range(len(vocab))))
        lines = (" ".join(r.choices(vocab, cum_weights=cum, k=12)) for _ in range(250000))
    elif name == "jsonfilter":
        lines = (json.dumps({"id": i, "ts": 1700000000 + i,
                             "level": r.choice(["info", "info", "info", "debug", "warn", "error"]),
                             "msg": f"request {r.getrandbits(40):x} handled by worker-{r.randint(1, 64)}",
                             "lat": r.randint(1, 1000)}, separators=(",", ":")) for i in range(200000))
    else:
        paths = ["/api/v1/users/%d", "/api/v2/users/%d", "/api/v2/orders/%d", "/static/app-%d.js", "/blog/post-%d"]
        lines = (f'10.0.{r.randint(0, 255)}.{r.randint(1, 254)} - - [30/Dec/2026:10:00:00 +0000] '
                 f'"{r.choice(["GET", "GET", "POST", "PUT"])} {r.choice(paths) % r.randint(1, 99999)} HTTP/1.1" '
                 f'{r.choice([200, 200, 200, 301, 404, 500, 503])} {r.randint(100, 50000)}' for _ in range(250000))
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(line + "\n" for line in lines)
    tmp.replace(path)
    return path


def read_about(folder):
    """The title and description from a folder's about.txt, or blanks. Without the two labels, line one is the title."""
    f = Path(folder) / ABOUT
    try:
        if f.is_symlink() or not f.is_file():  # a link could pull a private file into a report you share
            return "", ""
        with open(f, encoding="utf-8-sig", errors="replace") as text:
            lines = text.read(4000).splitlines()
    except OSError:
        return "", ""
    got, key = {"title": [], "description": []}, "title"
    for line in filter(str.strip, lines):
        label, colon, rest = line.partition(":")
        if colon and label.strip().lower() in got:
            key, line = label.strip().lower(), rest
        got[key].append(line)
        if key == "title":
            key = "description"
    return tidy(" ".join(got["title"])), tidy(" ".join(got["description"]))


def tidy(text):
    return " ".join(ui.clean(text or "").split()).rstrip(".")


def save_about(folder, title, about):
    try:
        with open(folder / ABOUT, "x", encoding="utf-8") as f:  # "x" never replaces a file
            f.write(f"title: {title}\ndescription: {about}\n")
        ui.info(f"Saved to {ABOUT} in that folder. Edit it any time to change the report.")
    except OSError:
        ui.info(f"Could not save {ABOUT} in that folder, so I'll ask again next time.")


def look_in(folder):
    """What a folder offers: (programs, possible input files). Only its top level is read."""
    files = sorted(f for f in Path(folder).iterdir() if f.is_file() and not f.name.startswith(".")
                   and f.name.lower() != ABOUT)
    programs = [f for f in files if f.suffix in LANGS]
    skip = {".md", ".toml", ".lock", ".exe", ".html", *LANGS}
    inputs = [f for f in files if f.stem.lower() == "input" and f.suffix not in LANGS]
    return programs, inputs or [f for f in files if f.suffix.lower() not in skip]


def problem(programs):
    langs = [LANGS[f.suffix] for f in programs]
    if "blood" not in langs:
        return "there is no .blood file"
    if len(set(langs)) < 2:
        return "there is nothing to compare Blood with (add a .rs, .py or .js file)"
    for lang in set(langs):
        if langs.count(lang) > 1:
            names = ", ".join(f.name for f in programs if LANGS[f.suffix] == lang)
            return f"there is more than one {LABEL[lang]} program ({names})"
    return None


def examples():
    return [d.name for d in sorted(EXAMPLES.iterdir()) if d.is_dir() and look_in(d)[0]]


def example_job(name):
    folder = EXAMPLES / name
    programs, inputs = look_in(folder)
    files, inp, title, _, about = own_job(programs, inputs[0] if inputs else make_input(name))
    return files, inp, title, f"demo {name}", about


def own_job(files, inp, title=None, about=None):
    """Title and description come from the options, else about.txt next to the Blood program, else the folder's name.
    The receipt gets file names only: full paths would leak your folder and user names."""
    folder = next((Path(f).resolve().parent for f in files if Path(f).suffix == ".blood"), Path.cwd())
    saved = read_about(folder)
    quote = lambda a: a if re.fullmatch(r"\w[\w.-]*", a) else f'"{a}"' if re.fullmatch(r"[\w. ()+,=@-]+", a) else shlex.quote(tidy(a))
    command = "run " + " ".join(quote(Path(f).name) for f in files) + f" --input {quote(Path(inp).name)}"
    return files, inp, tidy(title) or saved[0] or tidy(folder.name), command, tidy(about) or saved[1]


def folder_job(folder, given_input=None, title=None, about=None):
    folder = Path(folder).resolve()
    if folder.parent == EXAMPLES and not (given_input or title or about):
        return example_job(folder.name)
    programs, inputs = look_in(folder)
    why = problem(programs)
    if why:
        die(f"{folder}: {why}. List the files you want instead of the folder.")
    if not given_input and len(inputs) != 1:
        found = "found " + ", ".join(f.name for f in inputs) if inputs else "found none"
        die(f"{folder}: which file is the input? ({found}) Pass it with --input.")
    return own_job(programs, given_input or inputs[0], title, about)


def ask_file(question, folder):
    while True:
        text = ui.ask(question).strip("\"'")
        for f in (Path(text).expanduser(), folder / text):
            if text and f.is_file():
                return f
        ui.error("I can't find that file. Try its full path.")


def guided():
    """No arguments: ask for a folder, show what is in it, confirm. Returns the jobs to run."""
    while True:
        text = ui.ask("Which folder are your programs in?", "examples").strip("\"'")
        folder = EXAMPLES if text == "examples" else Path(text).expanduser()
        if not folder.is_dir():
            ui.error(f"There is no folder at {folder}")
            continue
        folder = folder.resolve()
        if folder == EXAMPLES:
            names = examples()
            pick = ui.choose("Which example?", [f"{n:<11}{' - '.join(filter(None, read_about(folder / n)))}" for n in names] + ["all of them"])
            return [example_job(n) for n in (names if pick == len(names) else [names[pick]])]
        if folder.parent == EXAMPLES and folder.name in examples():
            return [example_job(folder.name)]
        programs, inputs = look_in(folder)
        subs = [d for d in sorted(folder.iterdir()) if d.is_dir() and not d.name.startswith(".")
                and look_in(d)[0]] if not programs else []
        if subs:
            folder = subs[ui.choose("No programs here, but these folders have some:", [d.name for d in subs])]
            programs, inputs = look_in(folder)
        for lang in dict.fromkeys(LANGS.values()):
            same = [f for f in programs if LANGS[f.suffix] == lang]
            if len(same) > 1:
                keep = same[ui.choose(f"Which {LABEL[lang]} program?", [f.name for f in same])]
                programs = [f for f in programs if f not in same or f == keep]
        why = problem(programs)
        if why:
            ui.error(f"In {folder}, {why}.")
            continue
        if len(inputs) == 1:
            inp = inputs[0]
        elif inputs and len(inputs) <= 20:
            inp = inputs[ui.choose("Which file should every program read as input?", [f.name for f in inputs])]
        else:
            inp = ask_file("Which file should every program read as input?", folder)
        ui.found([(LABEL[LANGS[f.suffix]], f.name) for f in programs], inp.name, inp.stat().st_size)
        if ui.yes("Race them?"):
            if not any(read_about(folder)):
                title = tidy(ui.ask("What should the report call it?", folder.name))
                about = tidy(ui.ask("What does it do? One line, or Enter to skip. Example: Sorting algorithm: sorts a million invoices"))
                save_about(folder, title, about)
                return [own_job(programs, inp, title, about)]
            return [own_job(programs, inp)]


def main():
    ap = argparse.ArgumentParser(prog=NAME, description="Did porting this to Blood pay off?",
                                 epilog="Run it with no arguments and it asks you for a folder.")
    ap.add_argument("--version", action="version", version=f"{NAME} {__version__} (Blood {BLOOD_VERSION})")
    sub = ap.add_subparsers(dest="cmd")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--runs", type=int, default=12, help="timed rounds (default 12)")
    common.add_argument("--warmup", type=int, default=2, help="untimed rounds first (default 2)")
    common.add_argument("--memory", default="512m", help="memory cap while timing (default 512m)")
    common.add_argument("--cpu", type=int, help="which CPU to pin to (default 2, or the last one on smaller machines)")
    common.add_argument("--timeout", type=int, default=60, help="seconds allowed per run (default 60)")
    common.add_argument("--no-wasm", action="store_true", help="skip the WebAssembly size check")
    common.add_argument("--open", action="store_true", help="open the HTML report")
    r = sub.add_parser("run", parents=[common], help="compare your own programs")
    r.add_argument("paths", nargs="+", help="a folder, or one .blood file plus .rs, .py or .js files")
    r.add_argument("--input", help="file fed to every program (a folder's own input file is found for you)")
    r.add_argument("--title", help="name on the report (default: from about.txt, else the folder name)")
    r.add_argument("--about", help="one line on what the program does (default: from about.txt)")
    d = sub.add_parser("demo", parents=[common], help="run the built-in examples")
    d.add_argument("name", nargs="?", choices=examples(), help="one example (default: all)")
    sub.add_parser("image", help="rebuild the Docker image")
    sub.add_parser("clean", help="remove the Docker image and generated example inputs")
    ui.setup()
    a = ap.parse_args()
    asking = a.cmd is None
    if asking:
        if not sys.stdin.isatty():
            ap.print_help()
            sys.exit(2)
        a = common.parse_args([], a)
    ui.banner()
    if a.cmd == "clean":
        return clean()
    if a.cmd == "image":
        docker_cpus()
        return ensure_image(rebuild=True)
    if a.runs < 3 or a.warmup < 0:
        die("--runs must be at least 3 and --warmup at least 0")
    if asking:
        jobs = guided()
    elif a.cmd == "demo":
        jobs = [example_job(n) for n in ([a.name] if a.name else examples())]
    elif len(a.paths) == 1 and Path(a.paths[0]).is_dir():
        jobs = [folder_job(a.paths[0], a.input, a.title, a.about)]
    elif not a.input:
        die("pass the input file with --input")
    else:
        jobs = [own_job(a.paths, a.input, a.title, a.about)]
    if a.cmd == "run" and not jobs[0][4]:
        ui.info(f"Tip: put an {ABOUT} next to your programs with 'title: ...' and 'description: ...' to say what was raced.")
    extra = "".join(f" --{k} {getattr(a, k)}" for k in ("runs", "warmup", "memory", "cpu", "timeout")
                    if getattr(a, k) != common.get_default(k)) + (" --no-wasm" if a.no_wasm else "")
    pages = [run(files, inp, title, f"{RUN_AS} {command}{extra}", about, a.runs, a.warmup, a.memory,
                 a.cpu, a.timeout, not a.no_wasm) for files, inp, title, command, about in jobs]
    if a.open or (asking and ui.yes("Open the report?" if len(pages) == 1 else "Open the reports?")):
        for page in pages:
            webbrowser.open(page.as_uri())


def start():
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        ui.error("stopped")
        sys.exit(130)
