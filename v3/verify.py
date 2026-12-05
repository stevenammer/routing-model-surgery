"""Independently verify the immutable GPU receipt from raw margin rows."""

import argparse
from itertools import product
import json
import math
from pathlib import Path
from statistics import fmean

POSITIONS = ("pivot", "delimiter", "final")
ARMS = ("matched", "sham", "random", "route_only", "letter_only")
STATES = ("local", "escalate")
FAMILIES = range(100, 112)
FIELDS = ("base", "irrelevant", "no_op_error", "full_donor_error")
EXPECTED = {
    "model": "Qwen/Qwen3.5-0.8B",
    "revision": "2fc06364715b967f1860aea9cf38778875588b17",
    "adapter_sha256": "74379dd31c9919ec28709000c37d597acf73b15350e95214a96d014a4b26ae96",
    "fixture_sha256": "3aec4a9969fb7ade16be99538081d6c4c3b1a5116d6f794339ec08e6b685e14c",
    "lock_sha256": "7aa5a4a6ffe45f248e37d1f4534e20a822e4b0a4407558e12f53ed4237a2ae67",
    "dtype": "float32",
    "site": 17,
    "transformers": "5.2.0",
}
CPU_EXPECTED = {
    **EXPECTED,
    "lock_sha256": "ee8b39c8fd056487cec13bd4d50b201d647fafd4754023bd83982c10b5957476",
    "compute": "Intel N100, CPU, 2 threads",
}


def verify(receipt, expected=EXPECTED):
    for name, value in expected.items():
        if receipt.get(name) != value:
            raise ValueError(f"Receipt identity mismatch: {name}")
    rows = receipt["rows"]
    by_case = {(r["family"], r["pair"], r["mapping"], r["state"]): r for r in rows}
    if len(rows) != 96 or set(by_case) != set(product(FAMILIES, range(2), ("A", "B"), STATES)):
        raise ValueError("Receipt must contain 96 unique, registered cases")
    for r in rows:
        if set(r["sites"]) != set(POSITIONS) or any(set(arms) != set(ARMS) for arms in r["sites"].values()):
            raise ValueError("Unexpected site or donor arm")
        scalars = [r[k] for k in FIELDS] + [v for arms in r["sites"].values() for v in arms.values()]
        if any(type(v) not in (float, int) or not math.isfinite(v) for v in scalars):
            raise ValueError("Non-finite or non-numeric case")
        if min(r["no_op_error"], r["full_donor_error"]) < 0:
            raise ValueError("Errors must be nonnegative")
    clean = {s: sum(r["base"] < 0 for r in rows if r["state"] == s) / 48 for s in STATES}
    no_op, full = [max(r[k] for r in rows) for k in FIELDS[2:]]
    noise_flips = sum((r["base"] > 0) != (r["irrelevant"] > 0) for r in rows)
    valid = {"cases": 96, "clean_accuracy": clean, "no_op_max_error": no_op,
             "full_donor_max_error": full, "irrelevant_flips": noise_flips, "sites": {}}
    for site in POSITIONS:
        edges, contrasts = {}, {}
        flips = dict.fromkeys(ARMS, 0)
        shifts = {arm: [] for arm in ARMS}
        for case, row in by_case.items():
            arms = row["sites"][site]
            base = row["base"]
            edges[case] = arms["matched"] - max(base, arms["random"], arms["sham"])
            contrasts[case] = arms["route_only"] - arms["letter_only"]
            for arm in ARMS:
                flips[arm] += base < 0 < arms[arm]
                shifts[arm].append(arms[arm] - base)
        family_edge = [fmean(v for k, v in edges.items() if k[0] == f) for f in FAMILIES]
        family_cross = [fmean(v for k, v in contrasts.items() if k[0] == f) for f in FAMILIES]
        by_direction = {s: fmean(v for k, v in edges.items() if k[-1] == s) for s in STATES}
        good_families = sum(v > 0 for v in family_edge)
        route_families = sum(v > 0 for v in family_cross)
        letter_families = sum(v < 0 for v in family_cross)
        edge, crossed = fmean(family_edge), fmean(family_cross)
        gate = (min(clean.values()) >= .9 and max(no_op, full) <= .0001 and edge >= .5
                and good_families >= 9 and min(by_direction.values()) > 0
                and flips["matched"] >= 24 and noise_flips <= flips["matched"] / 4)
        crossed_label = "inconclusive"
        if gate and crossed >= .5 and route_families >= 9:
            crossed_label = "route"
        if gate and crossed <= -.5 and letter_families >= 9:
            crossed_label = "letter"
        valid["sites"][site] = {
            "mean_edge": edge, "positive_families": good_families, "direction_edges": by_direction,
            "toward_flips": flips, "mean_shift": {arm: fmean(values) for arm, values in shifts.items()},
            "route_minus_letter": crossed, "route_wins_families": route_families,
            "letter_wins_families": letter_families, "gate_met": gate, "crossed_evidence": crossed_label,
        }

    def compare(actual, expected):
        if isinstance(expected, dict):
            return set(actual) == set(expected) and all(compare(actual[k], v) for k, v in expected.items())
        if isinstance(expected, float):
            return type(actual) in (float, int) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
        return type(actual) is type(expected) and actual == expected

    if not compare(receipt["summary"], valid):
        raise ValueError("Worker summary disagrees with independent arithmetic")
    return valid


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("--cpu", action="store_true", help="Verify the separately locked CPU receipt")
    args = p.parse_args()
    print(json.dumps(verify(json.loads(args.receipt.read_text()), CPU_EXPECTED if args.cpu else EXPECTED), indent=2))
