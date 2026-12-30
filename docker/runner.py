"""Runs inside the container. `build` compiles every program; `bench` times them;
`wasm` builds the compiled languages for WebAssembly, measures the files and runs each one once.

/job is the host folder and is read-only. Results leave through stdout, binaries through /out.
"""
import gzip, hashlib, json, os, re, shutil, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

JOB, OUT = "/job", "/out"
CPU = open("/opt/bench-cpu").read().strip()  # x86-64-v3 on Intel and AMD, generic on Arm

BUILD_LIMIT = 15 * 60  # seconds; a compiler can be made to run for ever


def tell(**event):
    """Progress for the host, on stderr. Only ever sent between timed runs."""
    print("@@" + json.dumps(event), file=sys.stderr, flush=True)


def sh(cmd, cwd=None, env=None):
    p = subprocess.Popen(cmd, cwd=cwd, env={**os.environ, **(env or {})}, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try:
        text, _ = p.communicate(timeout=BUILD_LIMIT)
        return p.returncode, text
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        return 124, f"stopped after {BUILD_LIMIT // 60} minutes"


def build_one(prog, out):
    src, lang = f"{JOB}/src/{prog['file']}", prog["lang"]
    if lang in ("python", "node"):
        dst = f"{out}/{prog['file']}"
        shutil.copy(src, dst)
        return 0, "", dst, None
    work = f"/work/build-{prog['id']}"
    shutil.copytree(f"/opt/templates/{lang}", work, symlinks=True)
    dst = f"{out}/{prog['id']}.bin"
    if lang == "rust":
        shutil.copy(src, f"{work}/src/main.rs")
        code, log = sh(["cargo", "build", "--release", "--offline", "--quiet"], work,
                       {"RUSTFLAGS": f"-C target-cpu={CPU}"})
        built = f"{work}/target/release/prog"
        cmd = f"cargo build --release (opt-level 3, thin LTO, 1 codegen unit, stripped, target-cpu={CPU})"
    else:
        text = open(src, encoding="utf-8").read()
        ns = re.search(r"^namespace\s+([\w.]+)", text, re.M)
        if not ns:
            return 1, "the .blood file needs a `namespace NAME` line", dst, None
        os.remove(f"{work}/main.blood")
        open(f"{work}/main.blood", "w", encoding="utf-8", newline="\n").write(text)
        built = f"{work}/prog"
        code, log = sh(["blood", "build", f"{ns[1]}.main", "-o", built], work, {"BLOOD_CPU": CPU})
        cmd = f"blood build {ns[1]}.main (release default, BLOOD_CPU={CPU})"
    if code == 0:
        shutil.copy(built, dst)
    return code, log, dst, cmd


def build(spec):
    out = OUT
    result = {}
    for prog in spec["programs"]:
        tell(now=prog["id"])
        t = time.monotonic()
        code, log, dst, cmd = build_one(prog, out)
        result[prog["id"]] = {"ok": code == 0, "log": log[-6000:], "path": dst, "flags": cmd,
                              "seconds": round(time.monotonic() - t, 2),
                              "size": os.path.getsize(dst) if code == 0 else None}
    return result


# Gives a WebAssembly program stdin and stdout, and nothing else: no folders, no environment.
WASI = """const {WASI} = require("node:wasi"), w = new WASI({version: "preview1", args: ["prog"], returnOnExit: true});
WebAssembly.instantiate(require("fs").readFileSync(process.argv[1]), w.getImportObject())
  .then(({instance}) => { process.exitCode = w.start(instance); });"""

# Node 22 crashes in its WASI layer once a program's memory grows, unless this shortcut is off.
NODE_FLAGS = ["--no-warnings", "--no-turbo-fast-api-calls"]


def wasm_one(prog, limit):
    lang, work = prog["lang"], f"/work/wasm-{prog['id']}"
    shutil.copytree(f"/opt/templates/{lang}", work, symlinks=True)
    text = open(f"{JOB}/src/{prog['file']}", encoding="utf-8").read()
    with open(f"{work}/main.blood" if lang == "blood" else f"{work}/src/main.rs", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    if lang == "rust":
        built = f"{work}/target/wasm32-wasip1/wasm/prog.wasm"
        code, log = sh(["cargo", "build", "--profile", "wasm", "--target", "wasm32-wasip1", "--offline", "--quiet"], work)
    else:
        built = f"{work}/prog.wasm"
        ns = re.search(r"^namespace\s+([\w.]+)", text, re.M)[1]
        code, log = sh(["blood", "build", f"{ns}.main", "--target", "wasm32-wasip1", "--opt", "z", "--lto", "full", "-o", built], work)
    if code:
        return {"error": "did not compile for WebAssembly", "log": log[-3000:]}
    out = f"{work}/output"
    try:
        with open(f"{JOB}/input", "rb") as i, open(out, "wb") as o:
            p = subprocess.run(["node", *NODE_FLAGS, "-e", WASI, built], stdin=i, stdout=o, stderr=subprocess.PIPE, timeout=limit)
    except subprocess.TimeoutExpired:
        return {"error": "was too slow as WebAssembly"}
    if p.returncode:
        return {"error": "failed as WebAssembly", "log": p.stderr[-3000:].decode("utf-8", "replace")}
    with open(built, "rb") as f:
        data = f.read()
    return {"size": len(data), "gzip": len(gzip.compress(data, 9)), "digest": digest(out)}


def wasm(spec):
    todo = [p for p in spec["programs"] if p["lang"] in ("blood", "rust")]
    with ThreadPoolExecutor(2) as pool:
        return dict(zip([p["id"] for p in todo], pool.map(lambda p: wasm_one(p, spec["timeout"]), todo)))


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tail(path, n=3000):
    with open(path, "rb") as f:
        f.seek(max(0, os.path.getsize(path) - n))
        return f.read().decode("utf-8", "replace")


def timed(argv, limit):
    """One measured run: (numbers, error). A program over the time limit is killed with its children."""
    with open("/work/stderr", "wb") as err:
        p = subprocess.Popen(["measure", "/work/input", "/work/output", "--", *argv],
                             stdout=subprocess.PIPE, stderr=err, text=True, start_new_session=True)
        try:
            text, _ = p.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
            return None, f"stopped after the {limit} second limit"
    nums = [int(x) for x in text.split()]
    if len(nums) != 4:
        return None, "could not be started\n" + tail("/work/stderr")
    if nums[3]:
        why = " (killed: probably over the memory limit)" if nums[3] == 137 else ""
        return None, f"exit status {nums[3]}{why}\n" + tail("/work/stderr")
    return nums, None


def cpu_model():
    m = re.search(r"model name\s*: (.+)", open("/proc/cpuinfo").read())
    return m[1] if m else None  # Arm Linux gives no name


def bench(spec):
    # Copy off the host mount: starting programs from a Windows bind mount is slow and noisy.
    os.makedirs("/work/bin", exist_ok=True)
    shutil.copy(f"{JOB}/input", "/work/input")
    argv = {}
    for p in spec["programs"]:
        local = "/work/bin/" + os.path.basename(p["path"])
        shutil.copy(p["path"], local)
        os.chmod(local, 0o755)
        argv[p["id"]] = {"python": ["/opt/python/bin/python3.14", local],
                         "node": ["node", local]}.get(p["lang"], [local])
    ids = list(argv)
    runs = {i: [] for i in ids}
    digests, errors = {i: set() for i in ids}, {}
    for r in range(-spec["warmup"], spec["runs"]):
        k = r % len(ids)
        for i in ids[k:] + ids[:k]:  # rotate the order so nobody always runs first
            if i in errors:
                continue
            tell(round=r + 1, now=i)
            nums, error = timed(argv[i], spec["timeout"])
            if error:
                errors[i] = error
                continue
            ns, us, rss, _ = nums
            tell(round=r + 1, done=i, ms=ns / 1e6)
            digests[i].add(digest("/work/output"))  # every run is checked, not only the first
            if r >= 0:
                runs[i].append({"wall_ms": ns / 1e6, "cpu_ms": us / 1e3, "rss_kib": rss})
    versions = {n: sh(c)[1].strip().splitlines()[0] for n, c in {
        "blood": ["blood", "--version"], "rust": ["rustc", "--version"],
        "python": ["/opt/python/bin/python3.14", "--version"], "node": ["node", "--version"]}.items()}
    versions["node"] = "Node.js " + versions["node"]
    return {"runs": runs, "digests": {i: sorted(d) for i, d in digests.items()}, "errors": errors,
            "host": {"cpu": cpu_model(), "kernel": os.uname().release, "arch": os.uname().machine,
                     "load": os.getloadavg()[0],
                     "cpus_allowed": sorted(os.sched_getaffinity(0))},
            "versions": versions}


if __name__ == "__main__":
    mode = sys.argv[1]
    spec = json.load(open(f"{JOB}/{mode}.json"))
    res = {"build": build, "bench": bench, "wasm": wasm}[mode](spec)
    print(json.dumps(res))
