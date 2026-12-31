import json, re, numpy as np
from prompts import panel
from cut import load, forward
P, meta = load("one"); L = json.load(open("labels_one.json"))
rows = panel(10); ids = lambda R: np.array([[meta["ids"][t] for t in r["tokens"]] for r in R])
at = {(r["family"], r["pair"], r["rule"], r["state"]): r for r in rows}
a = forward(P, meta, ids(rows))[1][0][:, 7]; b = forward(P, meta, ids([at[r["family"], 1-r["pair"], r["rule"], 1-r["state"]] for r in rows]))[1][0][:, 7]
d = np.abs(a - b).max(0)
print("after sublayer 0, last token, entries that differ:", [(L[i], round(float(d[i]), 3)) for i in np.nonzero(d > 1e-3)[0]])
