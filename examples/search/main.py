"""Build a full-text index, then rank documents for each query with BM25."""
import math
import sys

lines = sys.stdin.read().splitlines()
n_queries = int(lines[0])
queries, docs = lines[1:1 + n_queries], lines[1 + n_queries:]

index, lengths = {}, []
for doc_id, doc in enumerate(docs):
    words = doc.split()
    lengths.append(len(words))
    for w in words:
        postings = index.setdefault(w, [])
        if postings and postings[-1][0] == doc_id:
            postings[-1][1] += 1
        else:
            postings.append([doc_id, 1])

K1, B = 1.2, 0.75
average = sum(lengths) / len(docs)
out = []
for q in queries:
    scores = {}
    for w in q.split():
        postings = index.get(w, [])
        idf = math.log(1.0 + (len(docs) - len(postings) + 0.5) / (len(postings) + 0.5))
        for doc_id, tf in postings:
            norm = tf + K1 * (1.0 - B + B * lengths[doc_id] / average)
            scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf * (K1 + 1.0) / norm
    best = sorted(scores.items(), key=lambda s: (-s[1], s[0]))[:5]
    out.append(q + ":" + "".join(f" {d}={math.floor(s * 1000.0 + 0.5)}" for d, s in best) + "\n")
sys.stdout.write("".join(out))
