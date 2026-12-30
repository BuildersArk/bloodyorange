const text = require("fs").readFileSync(0, "utf8");
const out = [];
let hits = 0, sum = 0;
for (const line of text.split("\n")) {
  if (!line) continue;
  const r = JSON.parse(line);
  if (r.level === "error" && r.lat > 500) {
    hits++;
    sum += r.lat;
    out.push(`${r.id} ${r.lat} ${r.msg}\n`);
  }
}
out.push(`total ${hits} ${sum}\n`);
process.stdout.write(out.join(""));
