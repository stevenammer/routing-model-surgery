import json
from pathlib import Path
from statistics import median

from policy import options

ROOT = Path(__file__).resolve().parent
cases = json.loads((ROOT / "cases.json").read_text())
rows = [json.loads(line) for line in (ROOT / "receipt.jsonl").read_text().splitlines()]

expected_order = [
    (name, arm) for i, (name, *_) in enumerate(cases)
    for arm in (("control", "checked") if i % 2 == 0 else ("checked", "control"))
]
if [(r["case"], r["arm"]) for r in rows] != expected_order:
    raise ValueError("The receipt does not have the declared cases and order")

by_case = {case: (options(rules), expected) for case, _, _, rules, expected in cases}
for row in rows:
    eligible, expected = by_case[row["case"]]
    allowed = list("ABQ") if row["arm"] == "control" else eligible
    if (row["eligible"] != eligible or row["allowed"] != allowed or row["expected"] != expected
            or row["answer"] not in allowed or row["cached_tokens"] != 0 or row["seconds"] <= 0):
        raise ValueError(f"Invalid row for {row['case']}")

for arm in ("control", "checked"):
    group = [row for row in rows if row["arm"] == arm]
    print(arm, json.dumps({
        "exact": sum(row["answer"] == row["expected"] for row in group),
        "ineligible": sum(row["answer"] not in row["eligible"] for row in group),
        "median_seconds": round(median(row["seconds"] for row in group), 3),
    }))
