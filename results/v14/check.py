"""Recount V14 from the saved rows with plain Python. It repeats the locked verdict rule and the two extra lines Instinct asked for."""
import json, pathlib
from statistics import median
o = json.loads((pathlib.Path(__file__).parent / "v14.json").read_text()); R = o["rows"]
def arm(e, a=1.0): return [r for r in R if r["edit"] == e and r["alpha"] == a]
size = median(abs(r["margin"]) for r in arm("noop", 0.0))
def look(X):
    right = [r["margin"] < 0 for r in X]; loc = [x for x, r in zip(right, X) if r["cond"] in (0, 2)]; esc = [x for x, r in zip(right, X) if r["cond"] in (1, 3)]
    return dict(right=sum(right), of=len(X), effect=round(sum(loc) / len(loc) + sum(esc) / len(esc) - 1, 3), firmness=round(median(abs(r["margin"]) for r in X) / size, 3),
                flipped=sum(r["margin"] > 0.4 for r in X), coin_flips=sum(abs(r["margin"]) <= 0.4 for r in X))
C = {n: look(arm(e, a)) for n, e, a in (("untouched", "noop", 0.0), ("add, wrong way", "add", 1.0), ("add, right way", "reverse", 1.0), ("remove", "remove", 1.0), ("replace", "replace", 1.0), ("fitted direction", "probe", 1.0), ("random, same size as remove", "random", 1.0))}
for k, v in C.items(): print(f"{k:28}", v)
x = C["remove"]
assert C["untouched"]["right"] >= 58 and C["add, wrong way"]["flipped"] >= 48 and C["add, right way"]["flipped"] < 4 and C["random, same size as remove"]["flipped"] + C["random, same size as remove"]["coin_flips"] <= 4
print("verdict:", "needed" if x["effect"] <= .25 else "not needed" if x["effect"] >= .875 and x["firmness"] >= .5 else "weakened, still right" if x["effect"] >= .875 else "can't tell")
print("block by block, middle gap between the letters (below 0 is right):")
for b in range(15, 24): print(" ", b, {n: round(median(r["lens"][str(b)] for r in arm(e, a)), 1) for n, e, a in (("untouched", "noop", 0.0), ("remove", "remove", 1.0), ("add", "add", 1.0))})
for name, cs in (("local", (0, 2)), ("escalate", (1, 3))):
    f = lambda X: median(abs(r["margin"]) for r in X if r["cond"] in cs)
    print(f"firmness left, {name}:", round(f(arm("remove")) / f(arm("noop", 0.0)), 2))
print("add, flipped by size:", {a: sum(r["margin"] > 0.4 for r in arm("add", a)) for a in (0.5, 0.75, 1.0, 1.25, 3.0)})
print("change on 40 unrelated prompts at size 1:", {e: round(o["side"][e]["1.0"], 3) for e in ("add", "remove", "random")})
