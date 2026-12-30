"""Requests, server errors and p50/p95/p99 response time for each API endpoint in a log."""
import sys

times, errors = {}, {}
for line in sys.stdin:
    _, method, path, status, micros = line.split()
    key = f"{method} {path}"
    times.setdefault(key, []).append(int(micros))
    if status >= "500":
        errors[key] = errors.get(key, 0) + 1

for key in sorted(times):
    t = sorted(times[key])
    p50, p95, p99 = (t[(len(t) - 1) * p // 100] for p in (50, 95, 99))
    print(key, len(t), errors.get(key, 0), p50, p95, p99, t[-1])
