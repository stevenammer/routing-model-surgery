"""Validate and score a V13 work folder without loading the model."""
from collections import Counter
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v12 import copies as training
from v13 import panels
from v13.panels import FAMILIES, atlas, single

KINDS = ("same", "early", "mlp")
STARTS = range(11, 15)
COPIES = [f"{kind}-{start}" for start in STARTS for kind in KINDS]
BLOCKS = range(24)
ARMS = single.ARMS + ("matched_sham",)
CONTROLS = ("sham", "matched_sham", "random")


def read(rows, panel=None):
    rows = list(rows)
    if not rows:
        raise ValueError("empty panel")
    if panel is None:
        panel = next((p for p, fs in FAMILIES.items() if rows[0]["family"] in fs), None)
    if panel not in FAMILIES:
        raise ValueError("unknown panel")
    missing = set(product(BLOCKS, FAMILIES[panel], (0, 1), atlas.LABELS, atlas.STATES))
    base = {}
    flips = {b: Counter(dict.fromkeys(ARMS, 0)) for b in BLOCKS}
    swaps = Counter()
    error = 0
    for r in rows:
        b, f, p = r["block"], r["family"], r["pair"]
        key = f, p, r["mapping"], r["state"]
        if any(type(x) != int for x in (b, f, p)) or (b, *key) not in missing:
            raise ValueError("unexpected or repeated row")
        missing.remove((b, *key))
        arms = r["arms"]
        numbers = [r.get(k) for k in ("base", "route_norm", "letter_norm")] + [r.get("swapped", 0)] + list(arms.values())
        if set(arms) != set(ARMS) or not all(type(x) in (float, int) and math.isfinite(x) for x in numbers):
            raise ValueError("bad arms or scores")
        if min(r["route_norm"], r["letter_norm"]) < 0 or base.setdefault(key, r["base"]) != r["base"]:
            raise ValueError("negative norm or inconsistent base")
        error = max(error, abs(arms["no_op"] - r["base"]))
        flips[b].update(a for a, value in arms.items() if r["base"] < 0 < value)
        swaps[b] += int(r["base"] < 0 < r.get("swapped", 0))
    if missing:
        raise ValueError("missing rows")

    right = {s: sum(v < 0 for k, v in base.items() if k[-1] == s) for s in atlas.STATES}
    worst = {a: max(c[a] for c in flips.values()) for a in CONTROLS}
    usable = panel != "D" and min(right.values()) >= 29 and error <= .0002 and max(worst["matched_sham"], worst["random"]) < 4 and worst["sham"] < 12
    decision = [b for b, c in flips.items() if c["route"] >= 16 and c["letter"] < 4]
    letter = [b for b, c in flips.items() if c["letter"] >= 48 and c["route"] < 4]
    old = letter[0] if letter and letter[0] - 1 in decision and max(decision) < letter[0] else None
    onset = next((b for b in BLOCKS[:-1] if min(flips[b]["letter"], flips[b+1]["letter"]) >= 12), None)
    handover = next((b for b in letter if b+1 in letter and
                     all(flips[j]["route"] < 16 for j in BLOCKS[b+2:])), None)
    unresolved = onset is None and flips[23]["letter"] >= 12
    return dict(right=right, no_op_error=error, onset=onset, handover=handover, usable=usable, unresolved=unresolved,
                flips=flips, rule_swap=swaps, v12_handover=old, **{"worst_" + a: n for a, n in worst.items()})


def usable(result):
    return result is not None and result["usable"]


def needs_b(a, first):
    return usable(a) and (first or a["onset"] != 15)


def verdict(copies):
    counts = Counter()
    repeats = 0
    confirmed = True
    different = False
    for kind in KINDS:
        first = True
        for start in STARTS:
            pair = copies.get(f"{kind}-{start}", {})
            a, b = pair.get("A"), pair.get("B")
            if not usable(a):
                continue
            if first:
                confirmed &= usable(b) and b["onset"] == 15
                first = False
            if a["onset"] == 15:
                counts[kind] += 1
            elif a["onset"] is not None:
                different = True
                if usable(b) and b["onset"] == a["onset"]:
                    repeats += 1
    if repeats >= 2:
        return "NO"
    if confirmed and not different and sum(counts.values()) >= 10 and all(counts[k] >= 3 for k in KINDS):
        return "YES"
    return "CAN'T TELL"


class Conflict(ValueError):
    """The work folder mixes identities. No verdict is safe."""


ROOT = Path(__file__).resolve().parents[1]
LOCKED = ("intervention.py", "v2/fixtures.py", "v2/competence.py", "v2/manifest.json",
          "v2/causal.py", "v2/verify_qualification.py", "v4/prefix.py", "v5/joint.py", "v9/atlas.py", "v11/single.py", "v12/copies.py",
          "v13/panels.py", "v13/scan.py", "v13/copies.py", "v13/score.py", "v13/colab_run.py")
INVALID = (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, IndexError, RecursionError)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def rows_hash(rows):
    return digest(json.dumps(rows, sort_keys=True, allow_nan=False).encode())


def fingerprint(data, who):
    # The 12-step check has a placement and seed but no saved adapter.
    code = {file: digest((ROOT / file).read_bytes()) for file in LOCKED}
    prompts = {p: list(panels.recipients(p)) for p in FAMILIES}
    prompts["map"] = list(atlas.fixtures("map"))
    binding = (who["kind"], who["start"], training.KINDS[who["kind"]],
               who.get("config_sha256"), who.get("weights_sha256"))
    metadata = {k: v for k, v in data.items() if k not in ("fingerprint", "rows")}
    return digest(json.dumps([code, prompts, atlas.MODEL, atlas.REVISION, binding, metadata],
                             sort_keys=True, allow_nan=False).encode())


def verify(data, who):
    if (data.get("model") != atlas.MODEL or data.get("revision") != atlas.REVISION
            or data.get("fingerprint") != fingerprint(data, who)):
        raise Conflict("stale or mismatched fingerprint")


def identity(folder, name):
    who = json.loads((folder / "identity.json").read_text())
    if name not in COPIES or f"{who['kind']}-{who['start']}" != name or who["seed"] != 20261229 + 1000 * who["start"]:
        raise Conflict("wrong copy")
    verify(who, who)
    for filename, key in (("adapter_model.safetensors", "weights_sha256"), ("adapter_config.json", "config_sha256")):
        if digest((folder / "adapter" / filename).read_bytes()) != who[key]:
            raise Conflict("adapter changed since training")
    receipt = json.loads((folder / "competence-receipt.json").read_text())
    verify(receipt, who)
    if receipt["adapter_sha256"] != who["weights_sha256"] or receipt["seed"] != who["seed"]:
        raise Conflict("wrong training receipt")
    return who


def load(folder, name, panel, who=None):
    if who is None:
        who = identity(folder, name)
    data = json.loads((folder / f"panel-{panel}.json").read_text())
    verify(data, who)
    if data["adapter_sha256"] != who["weights_sha256"] or data["panel"] != panel:
        raise Conflict("wrong adapter or panel")
    if data["rows_sha256"] != rows_hash(data["rows"]):
        raise ValueError("damaged rows")
    if any("swapped" not in r for r in data["rows"]):
        raise ValueError("saved rows lack the rule swap")
    return read(data["rows"], panel)


def failures(folder):
    path = folder / "FAILED"
    if not path.exists():
        return {}
    try:
        failed = json.loads(path.read_text())
    except ValueError:
        failed = "unreadable failure record"
    if not isinstance(failed, dict) or not failed.keys() <= {"train", "A", "B", "D"}:
        # Older drivers recorded only an exception string. Neither scan can be trusted.
        return dict.fromkeys(("A", "B", "D"), str(failed))
    return failed


def main(folder):
    copies, hashes = {}, {}
    conflict = False
    for kind in KINDS:
        check = Path(folder) / "checks" / kind / "canary-receipt.json"
        if check.exists():
            try:
                receipt = json.loads(check.read_text())
                verify(receipt, receipt)
                if (receipt["kind"], receipt["start"], receipt["steps"], receipt["passed"]) != (kind, 11, 12, True):
                    raise Conflict("wrong or failed check")
            except INVALID as exc:
                print(kind, "invalid check", exc)
                conflict = True
    for name in COPIES:
        at = Path(folder) / name
        print(f"\n{name}")
        copies[name] = {"A": None, "B": None}
        try:
            failed = failures(at)
        except INVALID as exc:
            print("FAILED unknown step", exc)
            failed = {"train": "unreadable failure record"}
        for step, reason in failed.items():
            print(name, "FAILED", step, reason)
        who = None
        if (at / "identity.json").exists() or any(at.glob("panel-*.json")):
            try:
                who = identity(at, name)
                digest = who["weights_sha256"]
                if digest in hashes:
                    raise Conflict(f"shares weights with {hashes[digest]}")
                hashes[digest] = name
            except INVALID as exc:
                print("invalid identity", exc)
                conflict = True
                continue
        for panel in ("A", "B", "D"):
            path = at / f"panel-{panel}.json"
            if not path.exists():
                if panel != "D":
                    print(panel, "missing")
                continue
            try:
                result = load(at, name, panel, who)
            except INVALID as exc:
                conflict |= isinstance(exc, Conflict)
                print(panel, "invalid", exc)
                continue
            if "train" in failed or panel in failed:
                print(panel, "excluded")
                continue
            if panel == "D":
                continue
            copies[name][panel] = result
            flips = result["flips"]
            worst = [f"{result['worst_'+a]}@{max(BLOCKS, key=lambda b: flips[b][a])}" for a in CONTROLS]
            onset = result["onset"]
            if result["unresolved"]:
                onset = "unresolved"
            print("panel local escalate no_op_error onset handover v12 usable sham@block matched_sham@block random@block")
            print(panel, *(result["right"][s] for s in atlas.STATES), round(result["no_op_error"], 7),
                  onset, result["handover"], result["v12_handover"], result["usable"], *worst)
            print("block", *ARMS, "rule_swap")
            for b, counts in flips.items():
                print(b, *(counts[a] for a in ARMS), result["rule_swap"][b])
    print("VERDICT WITHHELD (identity conflict)" if conflict else verdict(copies))
    return copies


if __name__ == "__main__":
    main(sys.argv[1])
