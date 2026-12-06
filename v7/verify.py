"""Independently replay the stored plans and summarize paired per-call timing."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
from v7.bind import fixtures, summarize


def verify(path):
    data = json.loads(path.read_bytes())
    if data["source_sha256"] != hashlib.sha256(Path(__file__).with_name("bind.py").read_bytes()).hexdigest():
        raise ValueError("Source mismatch")
    rows = data["rows"]
    fields = ("key", "intent", "caller", "records")
    namespace = [{k: row[k] for k in fields} for row in rows]
    if namespace != list(fixtures()):
        raise ValueError("Fixture coverage or identity mismatch")
    if summarize(rows) != data["summary"]:
        raise ValueError("Summary does not match raw outcomes")
    intent_times = [row["intent_call"]["seconds"] for row in rows]
    full_times = [call["seconds"] for row in rows for call in row["full_calls"]]
    result = {**data["summary"], "model": data["model"],
              "separate_model_calls": len(intent_times), "combined_model_calls": len(full_times),
              "model_seconds_sum_separate": sum(intent_times), "model_seconds_sum_combined": sum(full_times),
              "model_seconds_p50_separate": median(intent_times), "model_seconds_p50_combined": median(full_times)}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    print(json.dumps(verify(parser.parse_args().receipt), indent=2))
