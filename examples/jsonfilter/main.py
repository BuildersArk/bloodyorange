import json
import sys

out = []
hits = total = 0
for line in sys.stdin.buffer:
    r = json.loads(line)
    if r["level"] == "error" and r["lat"] > 500:
        hits += 1
        total += r["lat"]
        out.append(f"{r['id']} {r['lat']} {r['msg']}\n")
out.append(f"total {hits} {total}\n")
sys.stdout.write("".join(out))
