// Shortest driving time between pairs of places on a road map (Dijkstra).
// JavaScript has no built-in heap, so this is a small binary min-heap of [time, place].
const less = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
class Heap {
  items = [];
  push(x) {
    const h = this.items;
    let i = h.push(x) - 1;
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (!less(x, h[up])) break;
      h[i] = h[up];
      i = up;
    }
    h[i] = x;
  }
  pop() {
    const h = this.items, top = h[0], x = h.pop();
    if (h.length === 0) return top;
    let i = 0;
    for (;;) {
      let kid = 2 * i + 1;
      if (kid >= h.length) break;
      if (kid + 1 < h.length && less(h[kid + 1], h[kid])) kid++;
      if (!less(h[kid], x)) break;
      h[i] = h[kid];
      i = kid;
    }
    h[i] = x;
    return top;
  }
}

const data = require("fs").readFileSync(0, "utf8").trim().split(/\s+/).map(Number);
let at = 0;
const places = data[at++], roads = data[at++], trips = data[at++];
const near = Array.from({ length: places }, () => []);
for (let i = 0; i < roads; i++) {
  const a = data[at++], b = data[at++], seconds = data[at++];
  near[a].push([b, seconds]);
  near[b].push([a, seconds]);
}
const out = [];
for (let i = 0; i < trips; i++) {
  const start = data[at++], end = data[at++];
  const best = new Array(places).fill(-1);
  const queue = new Heap();
  queue.push([0, start]);
  let settled = 0;
  while (queue.items.length) {
    const [time, place] = queue.pop();
    if (best[place] >= 0) continue;
    best[place] = time;
    settled++;
    if (place === end) break;
    for (const [other, seconds] of near[place]) {
      if (best[other] < 0) queue.push([time + seconds, other]);
    }
  }
  out.push(`${start} ${end} ${best[end]} ${settled}\n`);
}
process.stdout.write(out.join(""));
