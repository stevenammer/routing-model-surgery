"""score3.py FOLDER : scores part 3 by PART3.md."""
import collections, glob, json, sys
from score import REF, f1, gap
print("step A:", open(sys.argv[1] + "/picked.json").read()); G = {}
for path in sorted(glob.glob(sys.argv[1] + "/test-*.jsonl")):
    rows = [json.loads(l) for l in open(path)]; m = rows[0]["model"]; R = collections.defaultdict(dict); T = collections.defaultdict(list); paper = {r["id"]: r["paper"] for r in rows}
    for r in rows: R[r["way"], r["view"]][r["id"]] = max(f1(r.get("a", ""), t) for t in REF[r["id"]]); T[r["way"], r["view"]].append(r)
    ids = sorted(set.intersection(*(set(v) for v in R.values()))); new = next(w for w, _ in R if w != "worker"); print(f"\n{m}: {len(ids)} questions, {sum('failed' in r for r in rows)} failed calls")
    for k, v in sorted(R.items()): t = T[k]; print(f"  {k[0]:7}{k[1]:6} score {100*sum(v[i] for i in ids)/len(ids):5.1f} | no answer given {sum(not r.get('a') for r in t)/len(t):5.1%} | wrote {sum(r.get('wrote', 0) for r in t)/len(t):.0f} tokens")
    for name, a, b in (("find over today, worker prompt", ("worker", "today"), ("worker", "find")), (f"find over today, {new}", (new, "today"), (new, "find")), (f"{new} over worker, find text", ("worker", "find"), (new, "find"))):
        g = [100 * z for z in gap(R, a, b, ids, paper)]; G[m, name.split(",")[0] + ("/new" if new in name else "")] = g; print(f"  {name}: {g[0]:+.1f} ({g[1]:+.1f} to {g[2]:+.1f})")
f, p = [v for (m, n), v in G.items() if m.startswith("lfm") and n.startswith("find") and n.endswith("/new")][0], [v for (m, n), v in G.items() if m.startswith("lfm") and "over worker" in n][0]; q = [v for (m, n), v in G.items() if m.startswith("qwen") and "over worker" in n][0]
print("\n1. Find helps LFM:", "YES" if f[0] >= 5 and f[1] > 0 else "NO"); print("2. The new prompt helps:", "YES" if p[0] >= 5 and p[1] > 0 and q[0] >= -2 else "NO")
