import sys
from collections import Counter

counts = Counter()
for line in sys.stdin:
    counts.update(line.split())
rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
sys.stdout.write("".join(f"{w} {n}\n" for w, n in rows))
