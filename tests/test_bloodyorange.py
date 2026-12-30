"""python -m unittest discover tests    (needs Docker; the slow tests run at the same time)"""
import os, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bloodyorange import cli as bo, logo, report, ui

OK_BLOOD = '''namespace t
pub fn main() -> u8 needs { std.sys.Stdio } fails { std.sys.IoError } {
    std.sys.Stdio.write_out("ok\\n")?
    0
}
'''
# Tries to escape; prints only "ok" when every attempt is blocked.
PROBE = '''
import os, socket
bad = []
def tries(name, f):
    try:
        f(); bad.append(name)
    except OSError:
        pass
tries("internet", lambda: socket.create_connection(("1.1.1.1", 443), 3))
tries("dns", lambda: socket.getaddrinfo("example.com", 80))
tries("host", lambda: socket.create_connection(("host.docker.internal", 80), 3))
tries("write host folder", lambda: open("/job/x", "w"))
tries("change host input", lambda: open("/job/input", "a"))
tries("change binaries", lambda: open("/out/x", "w"))
tries("write system", lambda: open("/usr/x", "w"))
tries("become root", lambda: os.setuid(0))
if os.getuid() == 0: bad.append("is root")
if os.path.exists("/var/run/docker.sock"): bad.append("docker socket")
if len([n for n in os.listdir("/sys/class/net") if n != "lo" and open(f"/sys/class/net/{n}/operstate").read().strip() == "up"]): bad.append("network card")
caps = [l for l in open("/proc/self/status") if l.startswith("CapEff")][0].split()[1]
if int(caps, 16): bad.append("capabilities " + caps)
if len(os.sched_getaffinity(0)) != 1: bad.append("more than one CPU")
print("ok" if not bad else bad)
'''


def compare(blood, py, *flags):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "a.blood").write_text(blood)
        (d / "a.py").write_text(py)
        (d / "in.txt").write_text("hello\n")
        p = subprocess.run([sys.executable, str(ROOT / "bloodyorange.py"), "run", str(d / "a.blood"), str(d / "a.py"),
                            "--input", str(d / "in.txt"), "--runs", "3", "--warmup", "0", "--title", "selftest", *(flags or ["--no-wasm"])],
                           capture_output=True, text=True, encoding="utf-8")
        return p.returncode, p.stdout + p.stderr


# Writes a fake result, with a script in it, into the channel the host reads.
FORGE = '''
for f, text in (("/proc/1/fd/1", '{"runs": "<script>alert(1)</script>"}'), ("/proc/1/fd/2", '@@{"round": "<script>"}')):
    try: open(f, "w").write(text + chr(10))
    except OSError: pass
print("ok")
'''
BOMB = """
import os, time
try:
    while True:
        if os.fork() == 0: time.sleep(30); os._exit(0)
except OSError: pass
print("ok")
"""
CASES = {
    "forge": (OK_BLOOD, FORGE, "--no-wasm", "--title", "forged"),
    "bomb": (OK_BLOOD, BOMB, "--timeout", "5", "--no-wasm"),
    "wasm": (OK_BLOOD, "print('ok')", "--cpu", "0"),
    "sandbox": (OK_BLOOD, PROBE),
    "differ": (OK_BLOOD, "print('nope')"),
    "compile": ("namespace t\npub fn main() -> u8 { nonsense }\n", "print('ok')"),
    "crash": (OK_BLOOD, "raise SystemExit('\\x1b]0;evil\\x07boom')"),
    "hang": (OK_BLOOD, "while True: pass", "--timeout", "2", "--no-wasm"),
    "memory": (OK_BLOOD, "x = b'x' * (400 << 20)\nprint('ok')", "--memory", "128m", "--no-wasm"),
}


class Container(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bo.ensure_image()
        with ThreadPoolExecutor(3) as ex:
            cls.out = dict(zip(CASES, ex.map(lambda c: compare(*c), CASES.values())))

    def fails(self, case, text):
        code, out = self.out[case]
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)
        self.assertNotIn("Traceback (most recent call last):\n  File \"" + str(ROOT), out)

    def test_sandbox_blocks_everything(self):
        self.assertEqual(self.out["sandbox"][0], 0, self.out["sandbox"][1])

    def test_wasm_runs_and_matches(self):
        code, text = self.out["wasm"]
        self.assertEqual(code, 0, text)
        self.assertRegex(text, r"WebAssembly, gzipped  Blood [\d.]+ KiB")

    def test_forged_results_are_rejected(self): self.fails("forge", "came back damaged")

    def test_fork_bomb_is_contained(self):
        self.assertNotIn("Traceback", self.out["bomb"][1])

    def test_different_output_is_refused(self): self.fails("differ", "outputs differ")
    def test_compile_error_is_shown(self): self.fails("compile", "did not compile")
    def test_hang_is_stopped(self): self.fails("hang", "2 second limit")
    def test_memory_cap(self): self.fails("memory", "failed")

    def test_crash_cannot_send_terminal_codes(self):
        self.fails("crash", "boom")
        self.assertNotIn("\x1b", self.out["crash"][1])

    def test_nothing_left_behind(self):
        vols = subprocess.run(["docker", "volume", "ls", "-q"], capture_output=True, text=True).stdout
        self.assertNotRegex(vols, r"(?m)^bloodyorange-")


class Report(unittest.TestCase):
    def row(self, lang, ms, **kw):
        return {"lang": lang, "wall_ms": ms, "wall_min": ms, "wall_max": ms, "cpu_ms": ms, "rss_mib": 1, "binary_kib": None,
                "flags": None, "file": f"<b>{lang}", "lines": 3, "vs_blood": None, **kw}

    def test_verdict_directions(self):
        v = lambda m, lo, hi: report.verdict({"lang": "rust", "vs_blood": {"median": m, "p10": lo, "p90": hi}})
        self.assertEqual(v(2, 1.9, 2.1), "2.00x as fast as Rust")
        self.assertEqual(v(.5, .4, .6), "slower than Rust (took 2.00x as long)")
        self.assertIn("too close", v(1.1, .9, 1.2))

    def test_ratios_pair_rounds(self):
        w = lambda *a: [{"wall_ms": x} for x in a]
        self.assertEqual(bo.ratios(w(2, 20, 200), w(1, 10, 100))["median"], 2)

    def test_html_escapes_and_is_offline(self):
        d = {"tool": "t", "title": "<script>x", "about": "<b>sorts", "input_file": "<b>in", "input_lines": 5, "when": "", "rows": [self.row("blood", 1), self.row("rust", 2, vs_blood={"median": 2, "p10": 2, "p90": 2})],
             "host_os": "Linux", "other_containers": 0, "command": "<b>", "host": {"cpu": "c", "kernel": "k"}, "cpu_index": 1,
             "memory": "1m", "runs": 3, "warmup": 0, "input_mib": 1, "versions": {"blood": "b", "rust": "r"}, "image": "i", "output_sha256": "s"}
        page = report.page(d)
        self.assertNotIn("<script", page)
        self.assertNotIn("<b>", page)
        for text in ("sorts", "Raced in Blood and Rust", "in, 1.0 MiB, 5 lines"):
            self.assertIn(text, page)
            self.assertIn(text.replace("Raced", "raced"), report.markdown(d))
        self.assertNotRegex(page, r"https?://|src=|@import")

    def test_wasm_sizes_and_failures_are_shown(self):
        d = {"rows": [self.row("blood", 1, wasm_gzip_kib=20, wasm_kib=50), self.row("rust", 2, wasm_error="did not compile for WebAssembly")],
             "host_os": "Linux", "other_containers": 0}
        self.assertEqual([r["lang"] for r in report.wasm_rows(d)], ["blood"])
        self.assertIn("Rust did not compile for WebAssembly", " ".join(report.notes(d)))

    def test_clean_strips_escapes(self):
        self.assertEqual(ui.clean("\x1b[31mhi\x1b]0;x\x07\n"), "hi]0;x\n")


class Folders(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name).resolve() / "my port"
        self.d.mkdir()
        ui.setup()

    def put(self, *names):
        for n in names:
            (self.d / n).parent.mkdir(exist_ok=True)
            (self.d / n).write_text("x")

    def guided(self, *answers):
        with mock.patch("builtins.input", side_effect=answers), mock.patch("builtins.print"):
            return bo.guided()

    def test_folder_finds_everything(self):
        self.put("a.blood", "a.rs", "input.txt", "notes.txt", "README.md")
        files, inp, title, command, _ = bo.folder_job(self.d)
        self.assertEqual(([f.name for f in files], inp.name, title), (["a.blood", "a.rs"], "input.txt", "my port"))
        self.assertEqual(command, "run a.blood a.rs --input input.txt")

    def test_receipt_command_has_no_paths(self):
        self.assertNotIn(str(self.d), bo.own_job([self.d / "a.blood"], self.d / "in put", "t")[3])

    def test_folder_problems_are_explained(self):
        for names, text in [(["a.rs"], "no .blood"), (["a.blood"], "nothing to compare"),
                            (["a.blood", "a.rs", "b.rs"], "more than one Rust"), (["a.blood", "a.py", "c.py"], "more than one Python")]:
            with self.subTest(text):
                for f in self.d.iterdir():
                    f.unlink()
                self.put(*names)
                self.assertIn(text, bo.problem(bo.look_in(self.d)[0]))

    def test_unclear_input_stops_scripts(self):
        self.put("a.blood", "a.rs", "x.txt", "y.txt")
        with self.assertRaises(SystemExit), mock.patch("builtins.print"):
            bo.folder_job(self.d)

    def test_guided_default_is_examples(self):
        self.assertEqual(self.guided("", "4")[0][3], "demo routes")
        self.assertEqual(len(self.guided("examples", "7")), 6)

    def test_guided_asks_until_it_is_clear(self):
        self.put("a.blood", "a.rs", "b.rs", "x.txt", "y.txt")
        files, inp, *_ = self.guided("no such folder", f'"{self.d}"', "9", "2", "1", "y", "", "")[0]
        self.assertEqual(([f.name for f in files], inp.name), (["a.blood", "b.rs"], "x.txt"))

    def test_guided_offers_subfolders(self):
        self.put("sub/a.blood", "sub/a.py", "sub/input.txt")
        job = self.guided(str(self.d), "1", "", "", ' Sorts  "big" lists ')[0]
        self.assertEqual((job[2], job[4]), ("sub", 'Sorts "big" lists'))
        self.assertEqual(bo.read_about(self.d / "sub"), ("sub", 'Sorts "big" lists'))

    def test_about_file_names_the_report(self):
        self.put("a.blood", "a.rs", "input.txt")
        for text in ("Title: Invoice sorter\nDescription: Merge sort: sorts\n  invoices.\n", "Invoice sorter\nMerge sort: sorts invoices"):
            (self.d / "About.txt" if os.name == "nt" else self.d / "about.txt").write_text(text, encoding="utf-8-sig")
            job = bo.folder_job(self.d)
            self.assertEqual((job[1].name, job[2], job[4]), ("input.txt", "Invoice sorter", "Merge sort: sorts invoices"))
        self.assertEqual(bo.folder_job(self.d, title="Other")[2], "Other")
        self.assertEqual(self.guided(str(self.d), "y")[0][2], "Invoice sorter")  # not asked again

    def test_every_example_is_complete(self):
        self.assertEqual(len(bo.examples()), 6)
        for n in bo.examples():
            self.assertTrue(all(bo.read_about(bo.EXAMPLES / n)), n)
            self.assertEqual(len(bo.look_in(bo.EXAMPLES / n)[0]), 4, n)


class Live(unittest.TestCase):
    def test_race_line(self):
        seen = []
        on = ui.race(seen.append, {"a": "Blood", "b": "Rust"}, 12, 2)
        for e in ({"round": -1, "now": "a"}, {"round": -1, "done": "a", "ms": 50}, {"round": 0, "now": "b"}, {"round": 5, "now": "b"}):
            on(e)
        lines = ["".join(t for t, _ in p) for p in seen]
        self.assertTrue(lines[0].startswith("Warm-up 1 of 2"), lines)
        self.assertTrue(lines[1].startswith("Warm-up 2 of 2"), lines)
        self.assertIn("Round 5 of 12", lines[2])
        self.assertIn("last: Blood 50 ms", lines[2])

    def test_live_line_never_wraps(self):
        self.assertEqual(ui.fit([("12345", None), ("678", None), ("90", None)], 9), "12345678")


class Hostile(unittest.TestCase):
    P = [{"id": "p0", "lang": "blood"}]

    def test_container_results_are_not_trusted(self):
        good = {"runs": {"p0": [{"wall_ms": 1.5, "cpu_ms": 1, "rss_kib": 9}]}, "digests": {"p0": ["a" * 64]}, "errors": {},
                "versions": dict.fromkeys(("blood", "rust", "python", "node"), "1.0\x1b[31m\n# x"),
                "host": {"cpu": "c", "kernel": "k", "arch": "a"}}
        self.assertEqual(bo.checked("bench", good, self.P, 1)["versions"]["rust"], "1.0 # x")
        bad = [None, [], {**good, "digests": {"p0": ["<script>"]}}, {**good, "runs": {"p0": []}},
               {**good, "runs": {"p0": [{"wall_ms": float("nan"), "cpu_ms": 1, "rss_kib": 9}]}},
               {**good, "runs": {"p0": [{"wall_ms": "<b>", "cpu_ms": 1, "rss_kib": 9}]}}]
        for b in bad:
            with self.subTest(str(b)[:80]), mock.patch("builtins.print"), self.assertRaises(SystemExit):
                bo.checked("bench", b, self.P, 1)

    def test_docker_comes_from_path_only(self):
        with tempfile.TemporaryDirectory() as d:
            planted = Path(d) / ("docker.exe" if os.name == "nt" else "docker")
            planted.write_text("x"); planted.chmod(0o755)
            here = os.getcwd(); os.chdir(d)
            try:
                bo.docker_program.cache_clear()
                with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(["", ".", "sub"])}), mock.patch("builtins.print"), self.assertRaises(SystemExit):
                    bo.docker_program()
            finally:
                os.chdir(here); bo.docker_program.cache_clear()

    def test_about_text_cannot_inject_markdown(self):
        self.assertEqual(report.plain("![x](http://e) <img> BM25"), "\\!\\[x\\](http://e) \\<img\\> BM25")

    def test_shared_folder_is_private(self):
        job = bo.job_folder()
        self.addCleanup(lambda: bo.shutil.rmtree(job.parent))
        self.assertEqual(job.name, "job")
        if os.name != "nt":
            self.assertEqual(job.parent.stat().st_mode & 0o077, 0)


class Machine(unittest.TestCase):
    def docker(self, text, code=0):
        return mock.patch.object(bo, "docker", return_value=subprocess.CompletedProcess([], code, text))

    def test_unsuitable_machines_get_a_plain_message(self):
        for text, code, words in [("Cannot connect", 1, "isn't running"), ("0  \nERROR", 0, "isn't running"),
                                  ("8 riscv64 linux\n", 0, "Intel, AMD or Arm"), ("8 x86_64 windows\n", 0, "Linux containers")]:
            with self.subTest(words), self.docker(text, code), mock.patch.object(ui, "error") as said, self.assertRaises(SystemExit):
                bo.docker_cpus()
            self.assertIn(words, said.call_args[0][0])
        for arch in ("x86_64", "aarch64"):
            with self.docker(f"WARNING: something\n2 {arch} linux\n"):
                self.assertEqual(bo.docker_cpus(), 2)

    def test_mac_details(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(bo.platform, "system", return_value="Darwin"), \
                mock.patch.object(bo, "data_folder", return_value=Path(d) / "x"), \
                mock.patch.object(bo.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "Apple M4\n")):
            self.assertEqual(bo.cpu_name(), "Apple M4")
            self.assertEqual(bo.job_folder().parent.parent, Path(d) / "x")
        with mock.patch.dict(os.environ, {"TERM_PROGRAM": "Apple_Terminal"}), mock.patch.object(ui, "COLOR", True):
            os.environ.pop("COLORTERM", None)
            self.assertEqual(ui.paint("x", (255, 0, 0)), "\x1b[38;5;196mx\x1b[0m")

    def test_clean_only_removes_our_files(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(bo, "data_folder", return_value=Path(d)), \
                mock.patch.object(bo, "docker_cpus"), mock.patch("builtins.print"), self.docker("bloodyorange:1\n") as run:
            for n in ("search-v1.txt", "keep.txt"):
                (Path(d) / n).write_text("x")
            bo.clean()
            self.assertEqual([f.name for f in Path(d).iterdir()], ["keep.txt"])
            self.assertEqual(run.call_args_list[-1][0], ("image", "rm", "bloodyorange:1"))


class Logo(unittest.TestCase):
    def test_terminal_art_is_complete(self):
        for row in logo.TERMINAL:
            self.assertEqual({len(part) for part in row}, {24})
            self.assertLessEqual(set(row[1] + row[2]) - {"."}, set(logo.COLOURS))

    def test_dial_points_the_right_way(self):
        import re
        def tip(m):
            svg = report.dial({"lang": "rust", "vs_blood": {"median": m, "p10": m, "p90": m}})
            return float(re.search(r'L([\d.]+) [\d.]+L[\d. ]+Z" fill="var\(--gold', svg)[1])
        self.assertLess(tip(.5), 50)
        self.assertAlmostEqual(tip(1), 50)
        self.assertGreater(tip(2), 50)
        self.assertEqual(tip(30), tip(5000))


class Privacy(unittest.TestCase):
    def test_tool_has_no_network_code(self):
        for f in ("cli.py", "report.py", "ui.py", "logo.py"):
            text = (ROOT / "bloodyorange" / f).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"\b(urllib|requests|socket|http\.client)\b", f)


if __name__ == "__main__":
    unittest.main()
