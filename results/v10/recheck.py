"""Work V10 out again from the saved numbers, with code written separately, plus two after-the-fact looks (marked)."""
import json, random, statistics as st
T = json.load(open("test.json")); own = [x["own"] for x in T]; y = [x["y"] for x in T]
def auc(s): # plain pair counting
    a = [v for v, t in zip(s, y) if t]; b = sorted(v for v, t in zip(s, y) if not t); import bisect
    return sum(bisect.bisect_left(b, v) + (bisect.bisect_right(b, v) - bisect.bisect_left(b, v)) / 2 for v in a) / len(a) / len(b)
print("own word AUROC %.4f | word match %.4f" % (auc(own), auc([x["match"] for x in T])))
f = lambda c: (sum(x["margin"] > c for x in T if x["y"]) / sum(y), sum(x["margin"] > c for x in T if not x["y"]) / (len(y) - sum(y)))
print("with no cutoff at all (it just answers): missing refused %.3f, good refused %.3f" % f(0))
