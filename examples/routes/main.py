"""Shortest driving time between pairs of places on a road map (Dijkstra)."""
import heapq
import sys

data = list(map(int, sys.stdin.buffer.read().split()))
places, roads, trips = data[:3]
near = [[] for _ in range(places)]
at = 3
for _ in range(roads):
    a, b, seconds = data[at:at + 3]
    near[a].append((b, seconds))
    near[b].append((a, seconds))
    at += 3

for _ in range(trips):
    start, end = data[at:at + 2]
    at += 2
    best = [-1] * places
    queue = [(0, start)]
    settled = 0
    while queue:
        time, place = heapq.heappop(queue)
        if best[place] >= 0:
            continue
        best[place] = time
        settled += 1
        if place == end:
            break
        for other, seconds in near[place]:
            if best[other] < 0:
                heapq.heappush(queue, (time + seconds, other))
    print(start, end, best[end], settled)
