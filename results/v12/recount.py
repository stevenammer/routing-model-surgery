"""Count V12 again from the raw rows, apart from v12/score.py. Also: prompts with a layout never trained on, the rule swap, and each copy's skill scores. Run from the repo root."""
import collections, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parents[1]))
from v2.fixtures import cases
from v11 import single
part = lambda n: n.split("_")[-1]; layout = lambda r: (tuple(sorted(map(part, r["required"]))), tuple((part(f), r["flags"][f]) for f in r["ordered_flags"]), r["local_key"])
seen = {layout(r) for r in cases() if r["split"] == "train"}; new = {(r["family"], r["pair"], r["local_key"], r["state"]) for r in single.fresh(("same_count",)) if layout(r) not in seen}
print(len(new), "of 64 prompts have a layout that isn't in training")
for name in ("same-1", "same-2", "mlp-1", "mlp-2", "early-1", "early-2"):
    d = json.loads((H / name / "final-token.json").read_text()); T = collections.defaultdict(lambda: collections.defaultdict(set)); right = set(); noop = 0
    for r in d["rows"]:
        k = (r["family"], r["pair"], r["mapping"], r["state"]); noop = max(noop, abs(r["arms"]["no_op"] - r["base"]))
        if r["base"] < 0: right.add(k); [T[r["block"]][a].add(k) for a, v in r["arms"].items() if v > 0]
    swap = collections.Counter(r["block"] for r in d["rule_swap"] if r["base"] < 0 < r["swapped"]); n = lambda b, a: len(T[b][a])
    print(f"\n{name}: right before editing {len(right)} of 64, biggest no-op change {noop:.6f}")
    print("  block: decision edit, letter edit, same-decision control, random control, stored vector right way, wrong way, rule swap | on new layouts: decision, letter")
    for b in range(11, 24): print(f"  {b}:", *(n(b, a) for a in ("route", "letter", "sham", "random", "stored_right", "stored_wrong")), swap[b], "|", *(len(T[b][a] & new) for a in ("route", "letter")))
    print("  last block where the decision edit flips any:", max(b for b in range(6, 24) if n(b, "route")), "| first where the letter edit flips any:", min(b for b in range(6, 24) if n(b, "letter")), "| worst same-decision control:", max(n(b, "sham") for b in range(6, 24)), "| worst random:", max(n(b, "random") for b in range(6, 24)))
    c = json.loads((H / name / "competence-receipt.json").read_text()); last = c["training_history"][-1]["dev"]["correct_and_total"]; print("  skill check after training:", sum(v[0] for v in last.values()), "of", sum(v[1] for v in last.values()), "in", len(last), "groups, worst group", min(v[0] for v in last.values()), "of", list(last.values())[0][1])
