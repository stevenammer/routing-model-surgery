"""After the fact, not in the locked rules: probe and own word at the SAME share of good questions refused. Papers resampled."""
import json, random, collections, numpy as np, sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
L, T = json.load(open("out/learn.json")), json.load(open("out/test.json")); HL, HT = (np.load(f"out/{n}.npz")["H"][:, 17].astype(np.float32) for n in ("learn", "test"))
yl, y = np.array([x["y"] for x in L]), np.array([x["y"] for x in T]); own = np.array([x["own"] for x in T]); sc = StandardScaler().fit(HL)
p = LogisticRegression(C=.001, class_weight="balanced", max_iter=2000).fit(sc.transform(HL), yl).decision_function(sc.transform(HT))
print("sklearn", sklearn.__version__, "| AUROC own %.4f inside %.4f" % (roc_auc_score(y, own), roc_auc_score(y, p)))
def caught(s, y, q): g = np.sort(s[y == 0]); return float((s[y == 1] > g[min(len(g) - 1, int((1 - q) * len(g)))]).mean())
rows = collections.defaultdict(list); [rows[x["paper"]].append(i) for i, x in enumerate(T)]; P = sorted(rows); r = random.Random(20); B = [np.array([j for _ in P for j in rows[r.choice(P)]]) for _ in range(2000)]
for q in (.05, .10, .128, .15, .20):
    d = np.sort([caught(p[i], y[i], q) - caught(own[i], y[i], q) for i in B]); print("good refused %4.1f%%: own catches %.1f%%, inside %.1f%%, difference %+.1f points (%+.1f to %+.1f)" % (100 * q, 100 * caught(own, y, q), 100 * caught(p, y, q), 100 * (caught(p, y, q) - caught(own, y, q)), 100 * d[50], 100 * d[1949]))
for who, m in (("held-back papers", 0), ("dev file", 1)): pass
g = np.sort([roc_auc_score(y[i], p[i]) - roc_auc_score(y[i], own[i]) for i in B]); print("gain %.4f, range %.4f to %.4f, share of resamples at 0.03 or more: %.2f" % (roc_auc_score(y, p) - roc_auc_score(y, own), g[50], g[1949], (g >= .03).mean()))
