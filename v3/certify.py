"""Generate a Lean certificate from an independently verified V3 receipt."""

import argparse
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

POSITIONS = ("pivot", "delimiter", "final")
ARMS = ("matched", "sham", "random", "route_only", "letter_only")
BASE_FIELDS = ("base", "irrelevant", "no_op_error", "full_donor_error")
EXPECTED = list(product(range(100, 112), range(2), ("A", "B"), ("local", "escalate")))
FORMAL = Path(__file__).resolve().parents[1] / "formal" / "PositionReceipt.lean"


def cert(receipt_path, formal=FORMAL):
    raw = receipt_path.read_bytes()
    doc = json.loads(raw)
    keys = lambda row: (row["family"], row["pair"], row["mapping"], row["state"])
    rows = {keys(row): row for row in doc["rows"]}
    if len(doc["rows"]) != 96 or set(rows) != set(EXPECTED):
        raise ValueError("Expected precisely the 96 registered cases")
    rows = [rows[key] for key in EXPECTED]
    binary_rows = []
    for r in rows:
        if set(r["sites"]) != set(POSITIONS) or any(set(arm) != set(ARMS) for arm in r["sites"].values()):
            raise ValueError("Unexpected site or arm")
        numbers = [r[k] for k in BASE_FIELDS] + [r["sites"][p][a] for p in POSITIONS for a in ARMS]
        if any(type(x) not in (float, int) or not math.isfinite(x) for x in numbers):
            raise ValueError("Non-finite or non-numeric case")
        binary_rows.append([float(x).as_integer_ratio() for x in numbers])
    scale = max(d for row in binary_rows for _, d in row)
    values = [tuple(n * (scale // d) for n, d in row) for row in binary_rows]
    if min(min(row[2:4]) for row in values) < 0:
        raise ValueError("Negative control error")

    def number(value):
        return f"({value})" if value < 0 else str(value)

    lean_rows = [
        "  ⟨" + ", ".join(number(i) for i in (family - 100, pair, int(mapping == "B"), int(state == "escalate")) + v[:4])
        + ", " + ", ".join("⟨" + ", ".join(map(number, v[start:start + 5])) + "⟩" for start in (4, 9, 14))
        + "⟩" for (family, pair, mapping, state), v in zip(EXPECTED, values, strict=True)
    ]
    clean = [sum(v[0] < 0 for k, v in zip(EXPECTED, values, strict=True) if k[-1] == state)
             for state in ("local", "escalate")]
    errors = [max(v[i] for v in values) for i in (2, 3)]
    noise = sum((v[0] > 0) != (v[1] > 0) for v in values)
    controls = all(count * 10 >= 48 * 9 for count in clean) and max(errors) * 10000 <= scale
    summary = doc["summary"]

    def exact_agrees(actual, expected):
        if isinstance(expected, dict):
            return set(actual) == set(expected) and all(exact_agrees(actual[k], v) for k, v in expected.items())
        if isinstance(expected, float):
            return type(actual) in (int, float) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
        return type(actual) is type(expected) and actual == expected

    def site(position, offset):
        parts = [v[offset:offset + 5] for v in values]
        edges = [a[0] - max(v[0], a[1], a[2]) for a, v in zip(parts, values, strict=True)]
        crossed = [a[3] - a[4] for a in parts]
        positives = sum(sum(edges[i:i + 8]) > 0 for i in range(0, 96, 8))
        wins = [sum(sign * sum(crossed[i:i + 8]) > 0 for i in range(0, 96, 8)) for sign in (1, -1)]
        directions = [sum(edges[i::2]) for i in range(2)]
        flips = [sum(v[0] < 0 < a[j] for a, v in zip(parts, values, strict=True)) for j in range(5)]
        shifts = [sum(a[j] - v[0] for a, v in zip(parts, values, strict=True)) for j in range(5)]
        gate = (controls and 2 * sum(edges) >= 96 * scale and positives >= 9 and min(directions) > 0
                and flips[0] >= 24 and noise * 4 <= flips[0])
        label = "inconclusive"
        if gate and 2 * sum(crossed) >= 96 * scale and wins[0] >= 9:
            label = "route"
        if gate and 2 * sum(crossed) <= -96 * scale and wins[1] >= 9:
            label = "letter"
        check = {
            "mean_edge": sum(edges) / (96 * scale), "positive_families": positives,
            "direction_edges": dict(zip(("local", "escalate"), [x / (48 * scale) for x in directions])),
            "toward_flips": dict(zip(ARMS, flips)), "mean_shift": dict(zip(ARMS, [x / (96 * scale) for x in shifts])),
            "route_minus_letter": sum(crossed) / (96 * scale), "route_wins_families": wins[0],
            "letter_wins_families": wins[1], "gate_met": gate, "crossed_evidence": label,
        }
        if not exact_agrees(summary["sites"][position], check):
            raise ValueError(f"Exact summary differs for {position}")
        fields = [sum(edges), *directions, positives, *flips, *shifts, sum(crossed), *wins]
        return "⟨" + ", ".join(map(number, fields)) + f", {str(gate).lower()}, .{label}⟩"

    overall = {k: v for k, v in summary.items() if k != "sites"}
    if not exact_agrees(overall, {"cases": 96, "clean_accuracy": dict(zip(("local", "escalate"), [c / 48 for c in clean])),
                                  "no_op_max_error": errors[0] / scale, "full_donor_max_error": errors[1] / scale,
                                  "irrelevant_flips": noise}):
        raise ValueError("Exact control summary differs")
    reported = ",\n    ".join(site(position, 4 + 5 * index) for index, position in enumerate(POSITIONS))
    nums = ", ".join(map(number, [*clean, noise, *errors]))
    return formal.read_text().rstrip() + f"""

-- Generated from receipt SHA-256 {sha256(raw).hexdigest()}.
namespace PositionV3Certificate

open PositionReceipt

def scale : Int := {scale}

def rows : List Case := [
""" + ",\n".join(lean_rows) + f"""
]

def reported : Report :=
  ⟨{nums},
    {reported}⟩

theorem verified : analyze rows scale = some reported := by
  decide +kernel

#print axioms verified

end PositionV3Certificate
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(cert(args.receipt))
