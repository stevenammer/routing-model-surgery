"""Generate a Lean check from the toy model's observed outcomes."""
import argparse
import json
from pathlib import Path
from v5.stitch import ARMS, REPLICATION_SEEDS, SEEDS, summarize


def convert(path, seeds):
    doc = json.loads(path.read_bytes())
    rows = sorted(doc["rows"], key=lambda r: (r["seed"], r["original"], r["recipient_slot"],
                                             r["donor_slot"], r["mapping"]))
    summary = summarize(rows, seeds)
    if doc["summary"] != summary:
        raise ValueError("Stored summary does not agree with recorded rows")
    text = Path(__file__).with_name("StitchReceipt.lean").read_text() + "\nnamespace StitchV5\n"

    def pair(values):
        if len(values) != 2 or not all(type(value) is int and value >= 0 for value in values):
            raise ValueError("Malformed prediction")
        return f"({values[0]}, {values[1]})"

    def score(items, arm):
        return [len(items),
                sum(r["arms"][arm][0] == (1 - r["original"]) for r in items),
                sum(r["arms"][arm][1] == r["recipient_slot"] for r in items),
                sum(r["arms"][arm] == [1 - r["original"], r["recipient_slot"]] for r in items),
                sum(r["arms"][arm][1] == r["donor_slot"] for r in items)]

    kept = [r for r in rows if r["clean"] == [r["original"], r["recipient_slot"]]
            and r["donor"] == [1 - r["original"], r["donor_slot"]]]
    for arm in ARMS:
        values = []
        for row in rows:
            key = [seeds.index(row["seed"]), row["original"], row["recipient_slot"], row["donor_slot"], row["mapping"]]
            fields = [*map(str, key), pair(row["clean"]), pair(row["donor"]), pair(row["arms"][arm])]
            values.append("⟨" + ", ".join(fields) + "⟩")
        table = ",\n  ".join(values)
        text += (f"\ndef cases_{arm} : List Trial := [\n  {table}\n]\n"
                 f"theorem verified_{arm} : analyze cases_{arm} = some ({score(rows, arm)}, {score(kept, arm)}) := by\n"
                 "  decide +kernel\n")
    return text + "\nend StitchV5\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("certificate", type=Path)
    parser.add_argument("--replication", action="store_true")
    args = parser.parse_args()
    args.certificate.write_text(convert(args.receipt, REPLICATION_SEEDS if args.replication else SEEDS))
