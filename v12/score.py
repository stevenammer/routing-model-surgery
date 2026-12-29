"""V12 verdicts from the raw rows, by the written rules. Usage: score.py FOLDER (holding same-1/final-token.json and so on)"""
import collections, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v9 import atlas

COPIES = [f"{k}-{s}" for k in ("same", "mlp", "early") for s in (1, 2)]


ARMS = {"route", "letter", "sham", "random", "no_op", "stored_right", "stored_wrong"}


def read(rows):
    blocks = list(range(6, 24)); want = {(b, f, p, k, s) for b in blocks for f in range(600, 608) for p in (0, 1) for k in "AB" for s in ("local", "escalate")}
    keys = [(r["block"], r["family"], r["pair"], r["mapping"], r["state"]) for r in rows]; base = collections.defaultdict(set)
    if len(keys) != len(want) or set(keys) != want: raise ValueError("rows missing or repeated")
    for r in rows:
        if set(r["arms"]) != ARMS or not all(map(math.isfinite, [r["base"], *r["arms"].values()])): raise ValueError("bad row")
        base[r["family"], r["pair"], r["mapping"], r["state"]].add(r["base"])
    if any(len(v) != 1 for v in base.values()): raise ValueError("starting scores differ between blocks")
    flips = {b: collections.Counter({a: sum(r["base"] < 0 < r["arms"][a] for r in rows if r["block"] == b) for a in sorted(ARMS)}) for b in blocks}
    right = {s: sum(min(v) < 0 for k, v in base.items() if k[3] == s) for s in ("local", "escalate")}; noop = max(abs(r["arms"]["no_op"] - r["base"]) for r in rows)
    decision = [b for b in blocks if flips[b]["route"] >= 16 and flips[b]["letter"] < 4]; letter = [b for b in blocks if flips[b]["letter"] >= 48 and flips[b]["route"] < 4]
    quiet = all(max(flips[b]["sham"], flips[b]["random"]) < 4 for b in decision + letter); b = letter[0] if letter else None
    hand = b if b and b - 1 in decision and max(decision) < b else None
    gate = atlas.gate([dict(r, arms=dict(r["arms"], same_rule=r["arms"]["route"])) for r in rows if r["block"] == 14])["passed"]
    return dict(right=right, no_op_error=noop, quiet=quiet, usable=min(right.values()) >= 29 and noop <= .0002 and quiet, decision_blocks=decision, letter_blocks=letter, handover=hand, v11_gate=bool(gate), flips=flips)


def verdicts(copies):
    same, moved = [copies[n] for n in COPIES[:2]], [copies[n] for n in COPIES[2:]]; repeat = lambda c: c["handover"] == 15 and c["v11_gate"]
    one = "NO" if any(c["usable"] and not repeat(c) for c in same) else "YES" if all(c["usable"] for c in same) else "CAN'T TELL"
    two = "NO" if any(c["usable"] and c["handover"] not in (15, None) for c in moved) else "YES" if one == "YES" and all(c["usable"] and c["handover"] == 15 for c in moved) else "CAN'T TELL"
    return one, two


def load(folder, name):
    at = Path(folder) / name
    if not (at / "final-token.json").exists(): return dict(usable=False, handover=None, v11_gate=False, missing=True), None
    who, d = json.loads((at / "identity.json").read_text()), json.loads((at / "final-token.json").read_text())
    if f"{who['kind']}-{who['start']}" != name or d["adapter_sha256"] != who["weights_sha256"]: raise ValueError(name + " holds another copy's result")
    return read(d["rows"]), who["weights_sha256"]


def main(folder):
    loaded = {n: load(folder, n) for n in COPIES}; got = {n: c for n, (c, _) in loaded.items()}; hashes = [h for _, h in loaded.values() if h]
    if len(hashes) != len(set(hashes)): raise ValueError("two copies have the same weights")
    for n, c in got.items():
        if c.get("missing"): print(n, "NO RESULT"); continue
        print(f"\n{n}: right before editing {c['right']['local']}/32 and {c['right']['escalate']}/32, no-op error {c['no_op_error']:.6f}, controls quiet {c['quiet']}, usable {c['usable']}, V11 gate at block 14 {c['v11_gate']}, handover {c['handover']}\n  decision blocks {c['decision_blocks']}  letter blocks {c['letter_blocks']}\n  block route letter same-decision random stored-right stored-wrong")
        for b, f in c["flips"].items(): print(f"  {b:5}", *(f"{f[a]:5}" for a in ("route", "letter", "sham", "random", "stored_right", "stored_wrong")))
    one, two = verdicts(got); print("\nQuestion 1, new starts:", one); print("Question 2, trained somewhere else:", two); return got


if __name__ == "__main__": main(sys.argv[1])
