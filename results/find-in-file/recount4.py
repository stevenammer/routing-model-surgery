"""Count part 4 again from rows/part4.jsonl, apart from the private scorer. The right first step is an ACT line naming ~/papers/PAPER.txt."""
import collections, json, random
from pathlib import Path
R = [json.loads(l) for l in (Path(__file__).parent / "rows/part4.jsonl").read_text().splitlines()]; S = collections.defaultdict(dict); P = collections.defaultdict(list); rng = random.Random(44)
for t in (False, True):
    A = [r for r in R if r["step"] == "answer" and r["think"] == t]; F = [r for r in R if r["step"] == "first" and r["think"] == t]
    for r in A: S[t][r["id"]] = r["score"]
    kind = collections.Counter("right file" if r["reply"] == "act" and r["asked"].rstrip("/").endswith(f"/papers/{r['paper']}.txt") else "copied the example path" if r["asked"] == "/full/path" else "asked for something else" if r["reply"] == "act" else "answered without the file" if r["reply"] == "done" else "nothing usable" for r in F)
    print("thinking allowed" if t else "thinking blocked", "| answers", len(A), "score %.1f" % (100 * sum(r["score"] for r in A) / len(A)), "hit the limit", sum(r["end"] == "length" for r in A), "tokens %.0f" % (sum(r["wrote"] for r in A) / len(A)), "| first steps", len(F), dict(sorted(kind.items())))
for r in R:
    if r["step"] == "answer" and r["think"]: P[r["paper"]].append(100 * (S[True][r["id"]] - S[False][r["id"]]))
G = list(P.values()); m = lambda g: sum(map(sum, g)) / sum(map(len, g)); b = sorted(m(rng.choices(G, k=len(G))) for _ in range(4000)); print("thinking minus blocked %+.1f (%+.1f to %+.1f), %d papers" % (m(G), b[100], b[3899], len(G)))
