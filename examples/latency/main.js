// Requests, server errors and p50/p95/p99 response time for each API endpoint in a log.
const stats = new Map();
for (const line of require("fs").readFileSync(0, "utf8").split("\n")) {
  if (!line) continue;
  const [, method, path, status, micros] = line.split(" ");
  const key = `${method} ${path}`;
  let s = stats.get(key);
  if (!s) stats.set(key, (s = { times: [], errors: 0 }));
  s.times.push(Number(micros));
  if (status >= "500") s.errors++;
}
const out = [];
for (const key of [...stats.keys()].sort()) {
  const { times: t, errors } = stats.get(key);
  t.sort((a, b) => a - b);
  const p = (n) => t[Math.floor(((t.length - 1) * n) / 100)];
  out.push(`${key} ${t.length} ${errors} ${p(50)} ${p(95)} ${p(99)} ${t[t.length - 1]}\n`);
}
process.stdout.write(out.join(""));
