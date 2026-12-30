// Build a full-text index, then rank documents for each query with BM25.
const lines = require("fs").readFileSync(0, "utf8").split("\n");
if (lines[lines.length - 1] === "") lines.pop();
const nQueries = Number(lines[0]);
const queries = lines.slice(1, 1 + nQueries), docs = lines.slice(1 + nQueries);

const index = new Map(), lengths = [];
docs.forEach((doc, id) => {
  const words = doc.split(" ");
  lengths.push(words.length);
  for (const w of words) {
    let postings = index.get(w);
    if (!postings) index.set(w, (postings = []));
    const last = postings[postings.length - 1];
    if (last && last[0] === id) last[1]++;
    else postings.push([id, 1]);
  }
});

const K1 = 1.2, B = 0.75;
const average = lengths.reduce((a, b) => a + b, 0) / docs.length;
const out = [];
for (const q of queries) {
  const scores = new Map();
  for (const w of q.split(" ")) {
    const postings = index.get(w) || [];
    const idf = Math.log(1.0 + (docs.length - postings.length + 0.5) / (postings.length + 0.5));
    for (const [id, tf] of postings) {
      const norm = tf + K1 * (1.0 - B + (B * lengths[id]) / average);
      scores.set(id, (scores.get(id) || 0.0) + (idf * tf * (K1 + 1.0)) / norm);
    }
  }
  const best = [...scores].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 5);
  out.push(q + ":" + best.map(([id, s]) => ` ${id}=${Math.floor(s * 1000.0 + 0.5)}`).join("") + "\n");
}
process.stdout.write(out.join(""));
