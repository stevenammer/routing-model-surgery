"""Verify the normalized synthetic receipts and print the counts used in the report."""
import json
from pathlib import Path
from statistics import median

DATA = json.loads(Path(__file__).with_name("receipt.json").read_text())
LABELS = {f"{status}{source}" for status in "DHQ" for source in (1, 2, 3)}


def summarize(rows, cases, arms):
    expected = {name: answer for name, _, answer in cases}
    by_arm = {arm: {} for arm in arms}
    for row in rows:
        group = by_arm[row["arm"]]
        case = row["case"]
        if case in group or row["expected"] != expected[case]:
            raise ValueError(f"Duplicate or mismatched case {case}")
        if row["guess"] not in LABELS or row["cached_tokens"] != 0 or row["seconds"] <= 0:
            raise ValueError(f"Invalid receipt for {case}")
        group[case] = row
    summary = {}
    for arm, group in by_arm.items():
        if group.keys() != expected.keys():
            raise ValueError(f"Missing cases for {arm}")
        seen = group.values()
        summary[arm] = {
            "exact": sum(row["guess"] == row["expected"] for row in seen),
            "correct_do": sum(row["guess"] == row["expected"] and row["expected"][0] == "D" for row in seen),
            "false_do": sum(row["guess"][0] == "D" and row["expected"][0] != "D" for row in seen),
            "median_seconds": round(median(row["seconds"] for row in seen), 3),
        }
    return summary


for phase, arms in (("diagnostic", ("example", "plain")), ("confirmation", ("example", "plain"))):
    trial = DATA[phase]
    result = summarize(trial["observations"], trial["cases"], arms)
    print(phase, json.dumps(result, sort_keys=True))
    if phase == "confirmation":
        confirmed = (result["plain"]["exact"] >= 7
                     and result["plain"]["exact"] - result["example"]["exact"] >= 2
                     and result["plain"]["false_do"] == 0)
        print("confirmation gate", "passed" if confirmed else "failed")
