"""Check receipt provenance and encode each panel as exact Lean integers."""
import argparse
import json
from pathlib import Path

from v5.joint import (ADAPTER_SHA256, FAMILIES, LABELS, MODEL, REVISION, ROOT,
                      SITES, SPANS, STATES, fixtures, sha, summarize)


def certificate(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    identity = dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256,
                    source_sha256=sha((ROOT / "v5/joint.py").read_bytes()),
                    protocol_sha256=sha((ROOT / "v5/PROTOCOL.md").read_bytes()),
                    fixture_sha256=sha(json.dumps(list(fixtures()), sort_keys=True).encode()),
                    transformers="5.2.0", dtype="float32")
    if any(data.get(key) != value for key, value in identity.items()):
        raise ValueError("Receipt identity mismatch")
    summary = summarize(data["rows"])
    if summary != data["summary"]:
        raise ValueError("Receipt summary disagrees with the raw rows")

    def constructor(values):
        return "⟨" + ", ".join(f"({n})" if n < 0 else str(n) for n in values) + "⟩"

    text = (ROOT / "v5/Receipt.lean").read_text() + f"\n-- Receipt SHA-256 {sha(raw)}\nnamespace JointV5\n"
    rows = sorted(data["rows"],
                  key=lambda r: (r["family"], r["pair"], LABELS.index(r["mapping"]), STATES.index(r["state"])))
    for site in map(str, SITES):
        for span in SPANS:
            packs = []
            for row in rows:
                arms = row["sites"][site][span]
                packs.append([row["base"], arms["matched"], arms["cross_pair"], arms["sham"], arms["random"],
                              arms["no_op"], row["oracle"], row["final_letter"]])
            ratios = [[float(n).as_integer_ratio() for n in pack] for pack in packs]
            scale = max(den for pack in ratios for _, den in pack)
            values = [[n * (scale // den) for n, den in pack] for pack in ratios]
            lean_rows = []
            for row, value in zip(rows, values, strict=True):
                keys = [row["family"] - FAMILIES.start, row["pair"],
                        LABELS.index(row["mapping"]), STATES.index(row["state"])]
                lean_rows.append(constructor([*keys, *value]))
            edges = [v[2] - max(v[0], v[3], v[4]) for v in values]
            stat = summary["sites"][site][span]
            report = [*(summary["clean"][s] for s in STATES),
                      *(stat["flips"][a] for a in ("matched", "cross_pair", "sham", "random")),
                      summary["final_letter_flips"], sum(edges),
                      *(sum(e for e, r in zip(edges, rows, strict=True) if r["mapping"] == key) for key in LABELS),
                      stat["positive_families"], summary["oracle_flips"], max(abs(v[0] - v[5]) for v in values)]
            name = f"{span}_{site}"
            expected = constructor(report)[:-1] + f", {str(stat['gate_met']).lower()}⟩"
            table = ",\n  ".join(lean_rows)
            text += (f"\ndef rows_{name} : List Case := [\n  {table}\n]\n"
                     f"theorem verify_{name} : analyze rows_{name} {scale} = some {expected} := by\n"
                     "  decide +kernel\n")
    return text + "\nend JointV5\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    args.certificate.write_text(certificate(args.receipt))
