"""AFTER seeing the results. The dim-level cuts use the key, so they explain misses and are not tests of the method."""
import json, re, numpy as np
from prompts import panel, rule
from cut import load, forward, letters, measure
from score import usable, first, onset
import compileall
def labels_of(name):
    return json.load(open(f"labels_{name}.json"))
for name in ("one", "two"):
    P, meta = load(name); L = labels_of(name)
    rows = panel(10); X = np.array([[meta["ids"][t] for t in r["tokens"]] for r in rows])
    at = {(r["family"], r["pair"], r["rule"], r["state"]): r for r in rows}
    D = np.array([[meta["ids"][t] for t in at[r["family"], 1 - r["pair"], r["rule"], 1 - r["state"]]["tokens"]] for r in rows])
    mine = forward(P, meta, X)[1]; don = forward(P, meta, D)[1]
    want = np.array([rule(r["tokens"]) for r in rows]); state = np.array([r["state"] for r in rows])
    group = lambda node: [i for i, l in enumerate(L) if re.sub(r"_\d+$", "", l.split(":")[0]) == node]
    print("== program", name, "first sublayer where the last token differs between the two decisions:")
    seen = {}
    for b in range(len(mine)):
        for i in np.nonzero(np.abs(mine[b][:, 7] - don[b][:, 7]).max(0) > 0.5)[0]:
            seen.setdefault(re.sub(r"_\d+$", "", L[i].split(":")[0]), b)
    print("  ", seen)
    for node in (["decision"] if name == "one" else ["decision1", "decision2", "either"]):
        d = group(node); res = []
        for b in range(len(mine)):
            def fn(v, b=b):
                v = v.copy(); v[:, d] = don[b][:, 7][:, d]; return v
            bad = letters(P, meta, forward(P, meta, X, (b, 7, fn))[0]) != want
            res.append((int(bad[state == 0].sum()), int(bad[state == 1].sum())))
        print("   swap only", node, "(0->1 | 1->0) by sublayer:", res)
print("== smaller noise steps, program one, panel A")
for sg in (1e-7, 1e-6, 1e-5, 3e-5, 1e-4, 3e-4):
    R = []
    for seed in range(5):
        P, meta = load("one", sg, 1000 + seed); R.append(measure(P, meta, panel(10), [7]))
    print(sg, "right", [sum(r["right"]) for r in R], "usable", [usable(r) for r in R],
          "swap first", [first(r["swap"][7], 12) for r in R], "random worst", [max(x["all"] for x in r["arms"]["random_control"]) for r in R])
