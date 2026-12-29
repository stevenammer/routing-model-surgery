"""Count V11 again from the raw rows, without using the run's own summary. A flip is a base below zero that ends above zero."""
import collections, json, sys
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "v11.json")); R = d["rows"]; F = collections.defaultdict(collections.Counter); N = collections.Counter(); E = collections.defaultdict(list)
for r in R:
    N[r["block"]] += 1; E[r["block"]].append(r["arms"]["route"] - max(r["arms"]["sham"], r["arms"]["random"]))
    for k, v in r["arms"].items(): F[r["block"]][k] += r["base"] < 0 < v
print("families", sorted({r["family"] for r in R}), "| rows", len(R), "| all right before editing", all(r["base"] < 0 for r in R), "| biggest no-op change %.6f" % max(abs(r["arms"]["no_op"] - r["base"]) for r in R))
print("block   n route letter same-decision random no-op stored-right stored-wrong rule-swap")
S = collections.Counter(r["block"] for r in d["rule_swap"] if r["base"] < 0 < r["swapped"])
for b in sorted(N): print(f"{b:5} {N[b]:3}", *(F[b][k] for k in ("route", "letter", "sham", "random", "no_op", "stored_right", "stored_wrong")), S[b])
for p in ("main", "irrelevant"):
    x = [r for r in d["other_prompts"] if r["panel"] == p]; print("other prompts", p, len(x), "right before", sum(r["base"] < 0 for r in x), "stored right way", sum(r["base"] < 0 < r["stored_right"] for r in x), "wrong way", sum(r["base"] < 0 < r["stored_wrong"] for r in x))
fam = collections.Counter(r["family"] for r in R if r["block"] == 14 and r["arms"]["route"] > 0); print("block 14 route flips by family", dict(sorted(fam.items())))
a, b = F[14], F[15]; print("Q1", a["route"] >= 16 and a["letter"] < 4, "Q2", b["letter"] >= 48 and b["route"] < 4, "Q3", a["stored_right"] >= 48 and a["stored_wrong"] < 4)
