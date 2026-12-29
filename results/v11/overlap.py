"""How many V11 test prompts share a layout with a training prompt once names and wording are removed, and do the results hold without them?"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(R))
from v2.fixtures import cases
from v11 import single
part = lambda name: name.split("_")[-1]
layout = lambda r: (tuple(sorted(map(part, r["required"]))), tuple((part(f), r["flags"][f]) for f in r["ordered_flags"]), r["local_key"])
exact = lambda r: (tuple(map(part, r["required"])), *layout(r)[1:])
train = [r for r in cases() if r["split"] == "train"]; seen, seen_exact = {layout(r) for r in train}, {exact(r) for r in train}
test = {(r["family"], r["pair"], r["local_key"], r["state"]): r for r in single.fresh(("same_count",))}
old = {k for k, r in test.items() if layout(r) in seen}
print(f"{len(test)} test prompts; {sum(exact(r) in seen_exact for r in test.values())} share a layout with a training prompt, {len(old)} if the order of the two required flags is ignored")
rows = json.loads((Path(__file__).parent / "v11.json").read_text())["rows"]
for name, keep in (("shared layout", lambda k: k in old), ("new layout", lambda k: k not in old)):
    for b in (14, 15):
        x = [r for r in rows if r["block"] == b and keep((r["family"], r["pair"], r["mapping"], r["state"]))]; f = lambda a: sum(r["base"] < 0 < r["arms"][a] for r in x)
        print(f"{name}, block {b}: {len(x)} prompts, decision edit {f('route')}, letter edit {f('letter')}, stored vector {f('stored_right')}")
