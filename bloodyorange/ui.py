"""Terminal output. Colour only on a real terminal, and never when NO_COLOR is set."""
import itertools, os, re, shutil, sys, threading, time
from contextlib import contextmanager

COLOR = False
ORANGE, PEEL, LEAF, SOFT, PINK, GOLD = (244, 114, 48), (255, 166, 87), (108, 190, 90), (140, 140, 140), (240, 90, 120), (250, 200, 80)
FALLBACK = str.maketrans({"█": "#", "▄": "#", "─": "-", "✓": "+", "✗": "x", "•": "*"})
utf8 = True


def setup():
    global COLOR, utf8
    COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM") != "dumb"
    if COLOR and os.name == "nt":
        os.system("")  # switches on colour codes in older Windows consoles
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        utf8 = False


def code(layer, rgb):
    """Apple's Terminal only gained full colour recently, so it gets the nearest of the 256 classic ones unless it says otherwise."""
    if os.environ.get("TERM_PROGRAM") == "Apple_Terminal" and os.environ.get("COLORTERM") not in ("truecolor", "24bit"):
        r, g, b = (0 if v < 48 else 1 if v < 115 else (v - 35) // 40 for v in rgb)
        return f"{layer};5;{16 + 36 * r + 6 * g + b}"
    return f"{layer};2;{rgb[0]};{rgb[1]};{rgb[2]}"


def paint(text, rgb, bold=False, back=None):
    if not COLOR:
        return text
    behind = ";" + code(48, back) if back else ""
    return f"\x1b[{'1;' if bold else ''}{code(38, rgb)}{behind}m{text}\x1b[0m"


def fade(text, a=ORANGE, b=GOLD):
    n = max(1, len(text) - 1)
    return "".join(paint(c, tuple(round(x + (y - x) * i / n) for x, y in zip(a, b)), True) for i, c in enumerate(text))


def say(text=""):
    print(text if utf8 else text.translate(FALLBACK), flush=True)


def clean(text):
    """Program output is untrusted: drop control codes so it cannot drive the terminal."""
    text = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", str(text))
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text)


def banner():
    from .logo import COLOURS, TERMINAL
    name, line = fade("bloodyorange"), paint("freshly squeezed benchmarks, 100% local", SOFT)
    say()
    if not (COLOR and utf8 and shutil.get_terminal_size().columns >= 70):
        say(f" {name}\n {line}")
        return
    for i, row in enumerate(TERMINAL):
        art = "".join(c if f == "." else paint(c, COLOURS[f], back=COLOURS.get(b)) for c, f, b in zip(*row))
        say("  " + art + "   " + {3: name, 4: line}.get(i, ""))


def title(text):
    name, _, rest = text.partition(":")
    say("\n " + paint(name, PEEL, True) + (paint(" ─" + rest, SOFT) if rest else ""))


def info(text):
    say(" " + paint("•", GOLD) + " " + text)


def error(text):
    say("\n " + paint("✗", PINK, True) + " " + clean(text))


def ask(question, default=None):
    hint = paint(f" (Enter for {default})", SOFT) if default else ""
    say(f"\n {paint('?', GOLD, True)} {question}{hint}")
    return input(" > ").strip() or default or ""


def yes(question):
    return ask(question + paint(" [Y/n]", SOFT)).lower() in ("", "y", "yes")


def choose(question, options):
    """Index of the option picked by number."""
    say(f"\n {paint('?', GOLD, True)} {question}")
    for i, o in enumerate(options, 1):
        say(f"   {paint(str(i), PEEL, True)}  {clean(o)}")
    while True:
        text = input(f" 1-{len(options)} > ").strip()
        if text.isdigit() and 1 <= int(text) <= len(options):
            return int(text) - 1


def found(programs, name, size):
    say()
    for lang, f in programs:
        say(f"   {paint('✓', LEAF, True)} {lang:<8} {clean(f)}")
    mib = f"{size / 2**20:.1f} MiB" if size >= 2**20 else f"{size / 1024:.1f} KiB"
    say(f"   {paint('✓', LEAF, True)} {'input':<8} {clean(name)} {paint(mib, SOFT)}")


def fit(parts, width):
    """Join (text, colour) parts, dropping whole parts from the end that would wrap the line."""
    out, used = "", 0
    for text, colour in parts:
        if used + len(text) > width:
            break
        out, used = out + (paint(text, colour) if colour else text), used + len(text)
    return out


def race(show, names, runs, warmup):
    """Turns the container's progress events into one live line."""
    last = {}

    def on_event(e):
        r = e["round"]
        if "ms" in e:
            last.update(name=names[e["done"]], ms=e["ms"])
            return
        done = 16 * max(0, r - 1) // runs
        show([(f"Round {r} of {runs}" if r > 0 else f"Warm-up {r + warmup} of {warmup}", GOLD),
              ("  " + "█" * done, ORANGE), ("░" * (16 - done), SOFT), (f"  running {names[e['now']]:<7}", None),
              (f"  last: {last['name']} {last['ms']:,.0f} ms" if last else "", SOFT)])
    return on_event


@contextmanager
def step(text):
    """A spinner line. The caller gets a function that replaces the text while it spins."""
    done, t, live = threading.Event(), time.monotonic(), [[(text, None)]]

    def show(parts):
        live[0] = [(text, None), (f"  {parts}", SOFT)] if isinstance(parts, str) else parts

    def spin():
        for f in itertools.cycle("◐◓◑◒"):
            parts = [(f" {f} ", ORANGE), *live[0], (f"  {time.monotonic() - t:.0f}s", SOFT)]
            sys.stdout.write("\r" + fit(parts, shutil.get_terminal_size().columns - 1) + "\x1b[K")
            sys.stdout.flush()
            if done.wait(0.12):
                return

    th = threading.Thread(target=spin, daemon=True) if COLOR and utf8 else None
    if th:
        th.start()
    mark, colour = "✗", PINK
    try:
        yield show
        mark, colour = "✓", LEAF
    finally:
        done.set()
        if th:
            th.join()
            sys.stdout.write("\r\x1b[K")
        secs = paint(f"{time.monotonic() - t:.1f}s", SOFT)
        say(f" {paint(mark, colour, True)} {text} {secs}")


def results(d, verdicts, out):
    from .report import LABEL, num
    top = max(r["wall_ms"] for r in d["rows"])
    say()
    say(paint(f"   {'':<9}{'':<30}{'time':>10}{'memory':>12}{'binary':>16}", SOFT))
    for r in d["rows"]:
        me = r["lang"] == "blood"
        bar = "▄" * max(1, round(28 * r["wall_ms"] / top))
        name, bar = LABEL[r["lang"]].ljust(9), bar.ljust(30)
        say(f"   {paint(name, ORANGE, True) if me else name}{paint(bar, ORANGE if me else SOFT)}{num(r['wall_ms'], 'ms'):>10}"
            f"{num(r['rss_mib'], 'MiB'):>12}{num(r['binary_kib'], 'KiB'):>16}")
    small = [f"{LABEL[r['lang']]} {num(r['wasm_gzip_kib'], 'KiB')}" for r in d["rows"] if r["wasm_gzip_kib"]]
    if small:
        say(f"\n   {paint('WebAssembly, gzipped', SOFT)}  {', '.join(small)}")
    say()
    for v in verdicts:
        icon, colour = ("✓", LEAF) if " as fast " in v else ("•", GOLD) if "too close" in v else ("✗", PINK)
        say(f"   {paint(icon, colour, True)} Blood was {v}")
    say(f"\n   {paint('report', SOFT)}  {os.path.relpath(out / 'report.html')}")
