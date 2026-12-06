"""Verify receipt identity and encode its observed margins as exact Lean integers."""
import argparse
import json
from pathlib import Path

from v4.prefix import (ADAPTER_SHA256, FAMILIES, LABELS, MODEL, PANELS, REVISION, ROOT,
                       SITES, STATES, fixtures, sha, summarize)


def certificate(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    identity = dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256,
                    source_sha256=sha((ROOT / "v4/prefix.py").read_bytes()),
                    protocol_sha256=sha((ROOT / "v4/PROTOCOL.md").read_bytes()),
                    fixture_sha256=sha(json.dumps(list(fixtures()), sort_keys=True).encode()),
                    transformers="5.2.0", dtype="float32")
    if any(data.get(key) != value for key, value in identity.items()):
        raise ValueError("Receipt identity mismatch.")
    summary = summarize(data["rows"])
    if summary != data["summary"]:
        raise ValueError("Receipt summary disagrees with its raw rows.")

    def number(n):
        return f"({n})" if n < 0 else str(n)

    def constructor(values):
        return "⟨" + ", ".join(map(number, values)) + "⟩"

    text = (ROOT / "v4/Receipt.lean").read_text() + f"\n-- Receipt SHA-256 {sha(raw)}\nnamespace PrefixV4\n"
    for panel in PANELS:
        rows = [r for r in data["rows"] if r["panel"] == panel]
        rows.sort(key=lambda r: (r["family"], r["pair"], LABELS.index(r["mapping"]), STATES.index(r["state"])))
        for site in map(str, SITES):
            packs = []
            for r in rows:
                arms = r["sites"][site]
                packs.append([r["base"], arms["matched"], arms["cross_pair"], arms["sham"], arms["random"],
                              arms["no_op"], arms["prefix_error"], r["final_letter"]])
            ratios = [[float(n).as_integer_ratio() for n in pack] for pack in packs]
            scale = max(den for pack in ratios for _, den in pack)
            vals = [[n * (scale // den) for n, den in pack] for pack in ratios]
            lean_rows = []
            for row, values in zip(rows, vals, strict=True):
                keys = [row["family"] - FAMILIES.start, row["pair"], LABELS.index(row["mapping"]), STATES.index(row["state"])]
                lean_rows.append(constructor([*keys, *values]))
            edges = [v[2] - max(v[0], v[3], v[4]) for v in vals]
            prefix = max(v[6] for v in vals)
            identity = max(abs(v[0] - v[5]) for v in vals)
            if min(v[6] for v in vals) < 0:
                raise ValueError("Prefix discrepancy must be nonnegative.")
            stat = summary[panel]["sites"][site]
            flips = [stat["flips"][arm] for arm in ("matched", "cross_pair", "sham", "random")]
            report = [*(summary[panel]["clean"][state] for state in STATES),
                      *flips, summary[panel]["final_letter_flips"], sum(edges),
                      sum(e for e, row in zip(edges, rows, strict=True) if row["mapping"] == "A"),
                      sum(e for e, row in zip(edges, rows, strict=True) if row["mapping"] == "B"),
                      stat["positive_families"], prefix, identity]
            name = f"{panel}_{site}"
            expected = constructor(report)[:-1] + f", {str(stat['gate_met']).lower()}⟩"
            table = ",\n  ".join(lean_rows)
            text += (f"\ndef rows_{name} : List Case := [\n  {table}\n]\n"
                     f"theorem verify_{name} : analyze rows_{name} {scale} = some {expected} := by\n"
                     "  decide +kernel\n")
    return text + "\nend PrefixV4\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    args.certificate.write_text(certificate(args.receipt))
