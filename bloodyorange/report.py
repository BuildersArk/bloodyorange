"""Turns one benchmark's data into receipt.json, receipt.md and report.html."""
import html, json, math, re

from .logo import SVG

ICON = "data:image/svg+xml," + SVG.replace('"', "'").replace("http:", "http%3A").replace("#", "%23").replace("<", "%3C").replace(">", "%3E")
LABEL = {"blood": "Blood", "rust": "Rust", "python": "Python", "node": "Node.js"}


def num(v, unit):
    if v is None:
        return "needs runtime"
    return f"{v:,.0f} {unit}" if v >= 100 else f"{v:.1f} {unit}"


def verdict(row):
    v = row["vs_blood"]
    if v["p10"] <= 1 <= v["p90"]:
        return f"too close to call against {LABEL[row['lang']]}"
    m = v["median"]
    return (f"{m:.2f}x as fast as {LABEL[row['lang']]}" if m > 1
            else f"slower than {LABEL[row['lang']]} (took {1 / m:.2f}x as long)")


def verdicts(d):
    return [verdict(r) for r in d["rows"] if r["vs_blood"]]


def wasm_rows(d):
    return sorted((r for r in d["rows"] if r.get("wasm_gzip_kib")), key=lambda r: r["wasm_gzip_kib"])


def notes(d):
    out = ["All programs produced identical output on every run.",
           "Times include process start-up, so Python and Node.js carry their runtime's launch cost.",
           "Everything ran on one CPU, so multi-threaded programs get no benefit here.",
           "Blood checks integer overflow in release builds; Rust's release default does not.",
           "Peak memory is the highest of all timed runs.",
           "Blood is early pre-alpha and bloodyorange is experimental. This result is for the versions listed here; another Blood release may change it."]
    if wasm_rows(d):
        out.append("WebAssembly files are built for size (WASI target) and run once to check the answer. They are not timed.")
    out += [f"{LABEL[r['lang']]} {r['wasm_error']}, so it has no WebAssembly size." for r in d["rows"] if r.get("wasm_error")]
    if d["host_os"] != "Linux":
        out.append(f"Measured in Docker's Linux VM on {d['host_os']}: compare programs within this receipt, not with other machines.")
    if d["other_containers"]:
        out.append(f"{d['other_containers']} other container(s) were running, which can add noise.")
    return out


def raced(d):
    """The languages, Blood first: 'Blood, Rust, Node.js and Python'."""
    names = [LABEL[r["lang"]] for r in sorted(d["rows"], key=lambda r: r["lang"] != "blood")]
    return ", ".join(names[:-1]) + " and " + names[-1]


def version(text):
    found = re.search(r"\d+\.\d+(\.\d+)?", text)
    return found[0] if found else text


def given(d):
    size = f"{d['input_mib']:.1f} MiB" if d["input_mib"] >= 1 else f"{d['input_mib'] * 1024:.1f} KiB"
    return f"{d['input_file']}, {size}, {d['input_lines']:,} lines"


def plain(text):
    """Text from about.txt may be pasted into a post or comment, so it can't add links, images or HTML there."""
    return re.sub(r"([\\`*_\[\]<>|!#~])", r"\\\1", text)


def markdown(d):
    top = max(r["wall_ms"] for r in d["rows"])
    w = max(len(LABEL[r["lang"]]) for r in d["rows"])
    lines = [f"## {plain(d['title'])}, raced in {raced(d)}", "", *([plain(d["about"]) + ".", ""] if d["about"] else []), "Blood was " + "; ".join(verdicts(d)) + ".", "",
             "| | Time (median) | Range | CPU time | Peak memory | Binary |", "|---|--:|--:|--:|--:|--:|"]
    lines += [f"| {LABEL[r['lang']]} | {num(r['wall_ms'], 'ms')} | {r['wall_min']:.1f} to {r['wall_max']:.1f} ms | "
              f"{num(r['cpu_ms'], 'ms')} | {num(r['rss_mib'], 'MiB')} | {num(r['binary_kib'], 'KiB')} |" for r in d["rows"]]
    small = wasm_rows(d)
    if small:
        lines += ["", "| WebAssembly size | Gzipped | Raw |", "|---|--:|--:|"]
        lines += [f"| {LABEL[r['lang']]} | {num(r['wasm_gzip_kib'], 'KiB')} | {num(r['wasm_kib'], 'KiB')} |" for r in small]
    lines += ["", "```text"] + [f"{LABEL[r['lang']]:<{w}}  {'█' * max(1, round(40 * r['wall_ms'] / top))} {num(r['wall_ms'], 'ms')}"
                                for r in d["rows"]] + ["```", ""]
    lines += [f"- {n}" for n in notes(d)]
    lines += ["", "| Program | File | Version | Lines of code |", "|---|---|---|--:|"]
    lines += [f"| {LABEL[r['lang']]} | `{re.sub('[|`]', ' ', r['file'])}` | {version(d['versions'][r['lang']])} | {r['lines']} |" for r in d["rows"]]
    lines += ["", f"**Setup:** {d['host']['cpu']}, Linux {d['host']['kernel']}, CPU {d['cpu_index']} only, {d['memory']} memory, "
              f"{d['runs']} rounds after {d['warmup']} warm-ups, input {given(d)}.",
              "", "**Versions:** " + "; ".join(d["versions"][r["lang"]] for r in d["rows"]) + ".", ""]
    lines += [f"- {LABEL[r['lang']]}: `{r['flags']}`" for r in d["rows"] if r["flags"]]
    lines += ["", f"**Reproduce:** `{d['command'].replace('`', ' ')}`", "", f"Image `{d['image'][:19]}`, output SHA-256 `{d['output_sha256'][:16]}`", ""]
    return "\n".join(lines)


CSS = """
:root{--page:#fbf6f0;--card:#fff;--ink:#1d1614;--soft:#6d625d;--line:#ece3da;--base:#cbbfb5;--blood:#f47230;--other:#aaa19b;--red:#d3213c;--rind:#f47230;--pith:#fff3e2;--gold:#fac850;--edge:#7d0f22;--flesh:#d3213c}
@media(prefers-color-scheme:dark){:root{--page:#0f0b0a;--card:#1b1513;--ink:#f5eee9;--soft:#aa9d96;--line:#332926;--base:#54463f;--blood:#e76624;--other:#776d67;--red:#ff6b7f}}
*{box-sizing:border-box}body{margin:0;background:var(--page);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:940px;margin:0 auto;padding:28px 20px 64px}.brand{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:700;letter-spacing:-.02em}.brand svg{width:44px;height:44px;flex:none}
.brand span{margin-left:auto;font-size:14px;font-weight:400;letter-spacing:0;color:var(--soft)}
h1{font-size:clamp(30px,5.4vw,46px);line-height:1.1;letter-spacing:-.03em;margin:30px 0 10px;text-wrap:balance}
h2{font-size:16px;margin:0 0 14px}h2 small{font-size:14px;font-weight:400;color:var(--soft)}.sub{color:var(--soft);margin:0 0 26px}
section{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin:0 0 16px}
.dials,.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:16px;margin:0 0 16px}.pair{grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr))}.pair section{margin:0}
.dial{margin:0;text-align:center}.dial svg{display:block;width:100%;max-width:210px;margin:0 auto}.dial text{font-size:5px;fill:var(--soft)}
.dial strong{display:block;font-size:34px;line-height:1.15;letter-spacing:-.03em;margin-top:4px}.dial p{margin:2px 0 0}.dial .sub{font-size:13px}
.row{display:grid;grid-template-columns:64px 1fr;gap:12px;align-items:center;padding:5px 0}
.plot{display:flex;align-items:center;gap:8px;border-left:1px solid var(--base);padding-right:110px}
.bar{height:22px;min-width:2px;border-radius:0 4px 4px 0;background:var(--other);flex:none}.blood .bar{background:var(--blood)}.blood .name,.blood .val{font-weight:650}.row:hover .bar{opacity:.8}
.val{white-space:nowrap;font-variant-numeric:tabular-nums}.none .val{color:var(--soft)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:7px 10px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--soft);font-weight:500}th:first-child,td:first-child{text-align:left;padding-left:0}tr:last-child td{border:0}
ul{margin:0;padding-left:20px}li{margin:4px 0}code{font:13px ui-monospace,Consolas,monospace;overflow-wrap:anywhere}dl{display:grid;grid-template-columns:90px 1fr;gap:6px 14px;margin:0;font-size:14px}dt{color:var(--soft)}dd{margin:0;min-width:0}
.what{font-size:20px;font-weight:650;color:var(--red);margin:30px 0 0}.what+h1{margin-top:2px}.lead{font-size:18px;margin:0 0 26px;max-width:62ch}.what-ran td:nth-child(2),.what-ran th:nth-child(2){text-align:left}.what-ran tr:last-child td{border:0}table+p,.scroll+.sub{margin:14px 0 0;font-size:14px}
.foot{color:var(--soft);font-size:14px;margin:12px 0 0}
.cmd{background:var(--page);border-radius:8px;padding:10px 12px;margin:0 0 16px}
@media print{section{break-inside:avoid}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def polar(r, degrees):
    a = math.radians(degrees)
    return f"{50 + r * math.cos(a):.2f} {50 - r * math.sin(a):.2f}"


def dial(row):
    """The logo as a gauge: straight up is equal speed, right is Blood faster, on a log scale that ends at 30x."""
    v, name = row["vs_blood"], LABEL[row["lang"]]
    m, close = v["median"], v["p10"] <= 1 <= v["p90"]
    angle = 90 - 80 * max(-1, min(1, math.log(m, 30)))
    flesh = "".join(f'<path d="M{polar(11, 180 - 36 * i - 18)}L{polar(36, 180 - 36 * i - 4)}A36 36 0 0 1 {polar(36, 180 - 36 * i - 32)}Z"/>' for i in range(5))
    big = "Too close" if close else f"{m:.2f}x" if m > 1 else f"{1 / m:.2f}x"
    text = f"to call against {name}" if close else f"as fast as {name}" if m > 1 else f"as long as {name} (Blood was slower)"
    return f"""<section class="dial"><svg viewBox="0 0 100 62" role="img" aria-label="Blood against {name}: {big} {text}">
<path d="M2 50a48 48 0 0 1 96 0a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4z" fill="var(--rind)"/><path d="M8.5 50a41.5 41.5 0 0 1 83 0z" fill="var(--pith)"/>
<g fill="var(--flesh)" stroke="var(--flesh)" stroke-width="2.5" stroke-linejoin="round">{flesh}</g>
<path d="M{polar(3.6, angle + 90)}L{polar(33, angle)}L{polar(3.6, angle - 90)}Z" fill="var(--gold)" stroke="var(--edge)" stroke-width="1.5" stroke-linejoin="round"/><circle cx="50" cy="50" r="5.5" fill="var(--gold)" stroke="var(--edge)" stroke-width="1.5"/>
<text x="3" y="60.5">30x slower</text><text x="97" y="60.5" text-anchor="end">30x faster</text></svg>
<strong>{big}</strong><p>{text}</p><p class="sub">80% of rounds: {v['p10']:.2f}x to {v['p90']:.2f}x its speed</p></section>"""


def chart(d, title, key, unit, rows=None, foot=""):
    rows = d["rows"] if rows is None else rows
    if not rows:
        return ""
    top = max(r[key] or 0 for r in rows)
    out = [f"<section><h2>{title} <small>shorter is better</small></h2>"]
    for r in rows:
        v, name = r[key], LABEL[r["lang"]]
        tip = f"{name}: {num(v, unit)}"
        if key == "wall_ms":
            tip += f" (range {r['wall_min']:.1f} to {r['wall_max']:.1f} ms)"
        cls = "row" + (" blood" if r["lang"] == "blood" else "") + (" none" if v is None else "")
        # The plot keeps 110px free on the right for the value label.
        bar = "" if v is None else f'<div class="bar" style="width:{100 * v / top:.2f}%"></div>'
        out.append(f'<div class="{cls}" title="{html.escape(tip)}"><div class="name">{name}</div>'
                   f'<div class="plot">{bar}<span class="val">{num(v, unit)}</span></div></div>')
    return "".join(out) + (f'<p class="foot">{foot}</p>' if foot else "") + "</section>"


def page(d):
    e = html.escape
    v = verdicts(d)
    body = "".join(
        f"<tr><td>{LABEL[r['lang']]}</td><td>{r['wall_ms']:.1f}</td><td>{r['wall_min']:.1f} to {r['wall_max']:.1f}</td>"
        f"<td>{r['cpu_ms']:.1f}</td><td>{r['rss_mib']:.1f}</td><td>{'' if r['binary_kib'] is None else format(r['binary_kib'], ',.0f')}</td></tr>"
        for r in d["rows"])
    ran = "".join(f"<tr><td>{LABEL[r['lang']]}</td><td><code>{e(r['file'])}</code></td><td>{e(version(d['versions'][r['lang']]))}</td><td>{r['lines']}</td></tr>"
                  for r in d["rows"])
    flags = "".join(f"<dt>{LABEL[r['lang']]}</dt><dd>{e(d['versions'][r['lang']])}"
                    + (f"<br><code>{e(r['flags'])}</code>" if r["flags"] else "") + "</dd>" for r in d["rows"])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(d['title'])}, {raced(d)} | {d['tool']}</title><link rel="icon" href="{ICON}"><style>{CSS}</style></head><body><main>
<header class="brand">{SVG.replace(' xmlns="http://www.w3.org/2000/svg"', ' aria-hidden="true"')}{d['tool']}<span>{d['when']}</span></header>
<p class="what">{e(d['title'])}</p><h1>Blood was {e(v[0])}</h1>
<p class="lead">{e(d['about'] + '. ' if d['about'] else '')}Raced in {raced(d)}.</p>
<div class="dials">{''.join(dial(r) for r in d['rows'] if r['vs_blood'])}</div>
{chart(d, 'Time, median', 'wall_ms', 'ms')}
<div class="pair">{chart(d, 'Peak memory', 'rss_mib', 'MiB')}{chart(d, 'Binary size', 'binary_kib', 'KiB')}</div>
{chart(d, 'WebAssembly size, gzipped', 'wasm_gzip_kib', 'KiB', wasm_rows(d), 'Before compression: ' + ', '.join(f"{LABEL[r['lang']]} {num(r['wasm_kib'], 'KiB')}" for r in wasm_rows(d)) + '. Each file was run to check it gives the same answer.')}
<section><h2>What was raced <small>same job, same input, identical output</small></h2><div class="scroll"><table class="what-ran"><tr><th>Program</th><th>File</th><th>Version</th><th>Lines of code</th></tr>{ran}</table></div>
<p class="sub">Input for every program: {e(given(d))}</p></section>
<section><h2>All numbers</h2><div class="scroll"><table><tr><th>Program</th><th>Time, ms</th><th>Range, ms</th><th>CPU, ms</th><th>Memory, MiB</th><th>Binary, KiB</th></tr>{body}</table></div></section>
<section><h2>Read this before sharing</h2><ul>{''.join(f'<li>{e(n)}</li>' for n in notes(d))}</ul></section>
<section><h2>Reproduce it</h2><p class="cmd"><code>{e(d['command'])}</code></p><dl><dt>Machine</dt><dd>{e(d['host']['cpu'])}, Linux {e(d['host']['kernel'])}</dd>
<dt>Limits</dt><dd>CPU {d['cpu_index']} only, {e(d['memory'])} memory, no network</dd><dt>Rounds</dt><dd>{d['runs']} timed, {d['warmup']} warm-up</dd>
{flags}<dt>Image</dt><dd><code>{e(d['image'])}</code></dd><dt>Output</dt><dd><code>{e(d['output_sha256'])}</code></dd></dl></section>
</main></body></html>"""


def write_reports(d, out):
    md = markdown(d)
    (out / "receipt.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    (out / "receipt.md").write_text(md, encoding="utf-8")
    (out / "report.html").write_text(page(d), encoding="utf-8")
