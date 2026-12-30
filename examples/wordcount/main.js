const text = require("fs").readFileSync(0, "utf8");
const counts = new Map();
for (const line of text.split("\n")) {
  for (const w of line.split(" ")) {
    if (w) counts.set(w, (counts.get(w) || 0) + 1);
  }
}
const rows = [...counts].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
process.stdout.write(rows.map(([w, n]) => `${w} ${n}\n`).join(""));
