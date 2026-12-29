import collections, json, random
from statistics import median
R = [json.loads(l) for l in open("rows.jsonl")]; W = ["today", "opens", "opens, thinks"]; ids = sorted({r["id"] for r in R}); assert len(ids) == 30 and collections.Counter((r["id"], r["way"], r["rep"]) for r in R) == collections.Counter((i, w, n) for i in ids for w in W for n in (1, 2, 3)), "rows missing or repeated"
S = {(i, w): sum(r["right"] for r in R if r["id"] == i and r["way"] == w) / 3 for i in ids for w in W}; rng = random.Random(30)
def gap(I, a, b):
    m = lambda x: 100 * sum(S[i, a] - S[i, b] for i in x) / len(x); d = sorted(m(rng.choices(I, k=len(I))) for _ in range(10000)); return m(I), d[250], d[9749]
FI, WR = [i for i in ids if i.startswith("file")], [i for i in ids if i.startswith("write")]
for name, I in (("short file jobs", [i for i in FI if "short" in i]), ("long file jobs", [i for i in FI if "long" in i]), ("all file jobs", FI), ("writing jobs", WR), ("everything", ids)):
    print(name, len(I), "jobs, 3 tries each")
    for w in W: v = [r for r in R if r["id"] in I and r["way"] == w]; print(f"  {w:14} right {sum(r['right'] for r in v)} of {len(v)} | handed up {sum(r['up'] for r in v)} | wrong {sum(not r['right'] and not r['up'] for r in v)} | middle job {median(r['s'] for r in v):.0f} s, slowest {max(r['s'] for r in v)} s | cut off {sum(c.get('end') == 'length' for r in v for c in r['calls'])}")
a, b, c = gap(FI, "opens", "today"), gap(ids, "opens, thinks", "opens"), gap(WR, "opens, thinks", "opens"); f = "%+.1f points (%+.1f to %+.1f)"
print("\n1. Opening the file helps:", f % a, "YES" if a[0] >= 20 and a[1] > 0 else "NO"); print("2. Thinking helps on top:", f % b, "| writing jobs", f % c, "YES" if b[0] >= 10 and b[1] > 0 and c[0] >= -8 else "NO")
