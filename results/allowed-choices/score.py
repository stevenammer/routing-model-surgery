"""score.py FOLDER : scores by RULES.md."""
import glob, json, random, sys
from cases import make
C = make()
def rng(d):
    r = random.Random(4); b = sorted(sum(r.choice(d) for _ in d) / len(d) for _ in range(2000)); return tuple(100 * v for v in (sum(d) / len(d), b[50], b[1949]))
print("code only, first that passes:", sum((c["passes"] or ["Q"])[0] == c["right"] for c in C), "of 400")
for p in sorted(glob.glob(sys.argv[1] + "/choices-*.jsonl")):
    R = [json.loads(l) for l in open(p)]; A = {}
    for x in R: assert (x["n"], x["way"]) not in A; A[x["n"], x["way"]] = x["a"]
    assert len(A) == 4 * 400 + 2 * 80, len(A); right = lambda way, S: [int(A[c["n"], way] == c["right"]) for c in S]; print("\n" + p.split("choices-")[1][:-6])
    for way in ("open", "told", "limited", "both"):
        print(f"  {way:8} {sum(right(way, C))} of 400 | by how many pass:", {k: f"{sum(right(way, S))}/{len(S)}" for k in range(4) for S in [[c for c in C if len(c['passes']) == k]]}, "| picked one that fails:", sum(A[c["n"], way] not in c["passes"] + ["Q"] for c in C), "| asked when it didn't need to:", sum(A[c["n"], way] == "Q" != c["right"] for c in C))
    d = lambda a, b, S: rng([x - y for x, y in zip(right(a, S), right(b, S))]); two = [c for c in C if len(c["passes"]) > 1]; bad = [c for c in C if c["wrong"]]
    a = d("limited", "open", C); print("  1. limited minus open %+.1f (%+.1f to %+.1f)" % a, "YES" if a[0] >= 10 and a[1] > 0 else "NO"); a = d("limited", "told", C); print("  2. limited minus told %+.1f (%+.1f to %+.1f)" % a, "YES" if a[0] >= 3 and a[1] > 0 else "NO" if a[2] < 3 else "CAN'T TELL")
    print("  3. two or three pass: limited minus told %+.1f (%+.1f to %+.1f)" % d("limited", "told", two), "| limited minus open %+.1f (%+.1f to %+.1f)" % d("limited", "open", two)); print("  4. check wrong, 80 cases: told", sum(right("told-wrong", bad)), "| limited", sum(right("limited-wrong", bad)), "| check right, same cases: told", sum(right("told", bad)), "| limited", sum(right("limited", bad)))
