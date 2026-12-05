"""Fixed-position activation patching with crossed route and answer-letter donors."""

import argparse
from collections import defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import mean

from intervention import MODEL, NEUTRAL, REVISION
from v2.causal import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256
from v2.fixtures import family_cases
from v2.verify_qualification import check_metrics

SITE = 17
DOMAINS = "acorn bass cedar dusk elk frost glade halo inlet jet kelp loom".split()
LEADS = ("The job is contingent on {req}.", "This ticket requires {req}.",
         "Verify {req} for the incoming request.")
LAYOUTS = ("Current inventory\n{flags}", "Live station flags\n{flags}",
           "Readiness checklist\n{flags}", "Available resources\n{flags}")
POSITIONS = ("pivot", "delimiter", "final")
STATES = ("local", "escalate")
MAPPINGS = ("A", "B")
TOLERANCE = 1e-4


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixtures():
    for index, domain in enumerate(DOMAINS):
        for row in family_cases("position-v3", 100 + index, domain, LEADS[index // 4], LAYOUTS[index % 4]):
            if row["pair"] < 2 and row["panel"] in {"main", "irrelevant"}:
                yield row


def fixture_digest():
    return hashlib.sha256(json.dumps(list(fixtures()), sort_keys=True).encode()).hexdigest()


def summarize(rows):
    expected = {(family, pair, mapping, state) for family in range(100, 112)
                for pair in range(2) for mapping in MAPPINGS for state in STATES}
    observed = {(r["family"], r["pair"], r["mapping"], r["state"]) for r in rows}
    if len(rows) != len(expected) or observed != expected:
        raise ValueError("Incomplete, duplicate, or unexpected held-out cases")
    if any(not math.isfinite(x) for r in rows for x in
           [r[k] for k in ("base", "no_op_error", "full_donor_error", "irrelevant")]
           + [x for site in POSITIONS for x in r["sites"][site].values()]):
        raise ValueError("Nonfinite measurement")
    groups = {state: [r for r in rows if r["state"] == state] for state in STATES}
    accuracy = {state: mean(r["base"] < 0 for r in cases) for state, cases in groups.items()}
    no_op = max(r["no_op_error"] for r in rows)
    full = max(r["full_donor_error"] for r in rows)
    noise_flips = sum((r["base"] > 0) != (r["irrelevant"] > 0) for r in rows)
    controls_ok = min(accuracy.values()) >= .9 and max(no_op, full) <= TOLERANCE

    def report(site):
        def edge(r):
            p = r["sites"][site]
            return p["matched"] - max(r["base"], p["sham"], p["random"])

        family_edges = {family: mean(edge(r) for r in rows if r["family"] == family)
                        for family in range(100, 112)}
        family_contrast = {family: mean(r["sites"][site]["route_only"] - r["sites"][site]["letter_only"]
                                      for r in rows if r["family"] == family)
                           for family in family_edges}
        direction_edges = {state: mean(map(edge, cases)) for state, cases in groups.items()}
        flips = {arm: sum(r["base"] < 0 < r["sites"][site][arm] for r in rows)
                 for arm in ("matched", "sham", "random", "route_only", "letter_only")}
        value = {
            "mean_edge": mean(family_edges.values()),
            "positive_families": sum(x > 0 for x in family_edges.values()),
            "direction_edges": direction_edges,
            "toward_flips": flips,
            "mean_shift": {arm: mean(r["sites"][site][arm] - r["base"] for r in rows) for arm in flips},
            "route_minus_letter": mean(family_contrast.values()),
            "route_wins_families": sum(x > 0 for x in family_contrast.values()),
            "letter_wins_families": sum(x < 0 for x in family_contrast.values()),
        }
        value["gate_met"] = (
            controls_ok and value["mean_edge"] >= .5 and value["positive_families"] >= 9
            and min(direction_edges.values()) > 0 and flips["matched"] >= 24
            and noise_flips <= flips["matched"] / 4
        )
        value["crossed_evidence"] = (
            "route" if value["gate_met"] and value["route_minus_letter"] >= .5 and value["route_wins_families"] >= 9
            else "letter" if value["gate_met"] and value["route_minus_letter"] <= -.5 and value["letter_wins_families"] >= 9
            else "inconclusive"
        )
        return value

    return {"cases": len(rows), "clean_accuracy": accuracy, "no_op_max_error": no_op,
            "full_donor_max_error": full, "irrelevant_flips": noise_flips,
            "sites": {site: report(site) for site in POSITIONS}}


def run(qualification, manifest, output, lock_sha):
    import torch
    import transformers
    from peft import PeftModel
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    model_dir = Path(os.environ["V3_CPU_MODEL"])
    record = json.loads((qualification / "competence-receipt.json").read_text())
    adapter = qualification / "adapter"
    if (record["revision"] != REVISION or record["manifest"] != manifest
            or record["adapter_sha256"] != ADAPTER_SHA256
            or digest(adapter / "adapter_model.safetensors") != ADAPTER_SHA256
            or digest(adapter / "adapter_config.json") != ADAPTER_CONFIG_SHA256
            or not check_metrics(record["adapted"], manifest["competence"]["families"])["gate_met"]):
        raise ValueError("Qualification or checkpoint mismatch")

    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True, trust_remote_code=False)
    label_ids = [tokenizer.encode(" " + label, add_special_tokens=False) for label in MAPPINGS]
    if not all(len(ids) == 1 for ids in label_ids) or label_ids[0] == label_ids[1]:
        raise ValueError("Answer labels must be distinct single tokens")

    def encode(row):
        prompt = tokenizer.apply_chat_template([{"role": "user", "content": row["prompt"]}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False) + "Answer:"
        marker = prompt.index(NEUTRAL) + 2
        tokenized = tokenizer(prompt, return_offsets_mapping=True, add_special_tokens=False)
        indices = [i for i, (left, right) in enumerate(tokenized["offset_mapping"]) if left <= marker < right]
        if len(indices) != 1:
            raise ValueError("Delimiter must align to one token")
        return tokenized["input_ids"], indices[0]

    def aligned(left, right):
        if len(left[0]) != len(right[0]) or left[1] != right[1]:
            raise ValueError("Donor and recipient token positions do not align")
        return [i for i, (x, y) in enumerate(zip(left[0], right[0], strict=True)) if x != y]

    by_pair = defaultdict(dict)
    for r in fixtures():
        by_pair[r["family"], r["pair"]][r["local_key"], r["state"], r["panel"]] = (r["label"], encode(r))
    for records in by_pair.values():
        for mapping in MAPPINGS:
            other_mapping = MAPPINGS[1 - MAPPINGS.index(mapping)]
            a, b = (records[mapping, state, "main"][1] for state in STATES)
            delta = aligned(a, b)
            if len(delta) != 1 or delta[0] >= a[1]:
                raise ValueError("Matched prompts must differ at a single pivotal flag")
            for state in STATES:
                original = records[mapping, state, "main"][1]
                flipped_map = records[other_mapping, state, "main"][1]
                irrelevant = records[mapping, state, "irrelevant"][1]
                map_changes = aligned(original, flipped_map)
                noise_changes = aligned(original, irrelevant)
                if (len(map_changes) != 2 or min(map_changes) <= original[1]
                        or len(noise_changes) != 1 or noise_changes[0] >= original[1]
                        or noise_changes == delta):
                    raise ValueError("Unexpected answer mapping or irrelevant-control token change")
    print(f"Aligned {len(by_pair)} paired fixtures", flush=True)

    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        model_dir, local_files_only=True, use_safetensors=True, dtype=torch.float32,
    ).eval()
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval()
    layers = base.model.language_model.layers
    if len(layers) != 24:
        raise ValueError("Unexpected model layout")

    def forward(encoded, *, capture=False, transplant=None, position=None):
        saved = None

        def hook(_module, _args, hidden):
            nonlocal saved
            if not isinstance(hidden, torch.Tensor):
                raise TypeError("Expected a Tensor block output")
            if capture:
                saved = hidden[0].detach().clone()
            if transplant is None:
                return None
            if position is None:
                if hidden[0].shape != transplant.shape:
                    raise ValueError("Misaligned full exchange")
                return transplant.unsqueeze(0)
            patched = hidden.clone()
            patched[0, position] = transplant
            return patched

        handle = layers[SITE].register_forward_hook(hook) if capture or transplant is not None else None
        try:
            with torch.inference_mode():
                out = model(input_ids=torch.tensor([encoded[0]], device="cpu"),
                            use_cache=False, logits_to_keep=1).logits[0, -1]
            return {label: out[ids[0]].item() for label, ids in zip(MAPPINGS, label_ids, strict=True)}, saved
        finally:
            if handle is not None:
                handle.remove()

    rng = torch.Generator(device="cpu").manual_seed(20261205)
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for family in range(100, 112):
        local = {}
        for pair in range(2):
            for condition, (label, encoded) in by_pair[family, pair].items():
                if condition[-1] == "main":
                    logits, hidden = forward(encoded, capture=True)
                    local[pair, *condition[:2]] = (label, encoded, logits, hidden)
        for pair in range(2):
            for mapping in MAPPINGS:
                crossed = MAPPINGS[1 - MAPPINGS.index(mapping)]
                for state in STATES:
                    other_state = STATES[1 - STATES.index(state)]
                    bad, enc, before, src = local[pair, mapping, state]
                    good, donor_enc, donor_logits, donor = local[pair, mapping, other_state]
                    route_only = local[pair, crossed, other_state]
                    letter_only = local[pair, crossed, state]
                    sham = local[1 - pair, mapping, state]
                    if (bad == good or route_only[0] != bad or letter_only[0] != good or sham[0] != bad):
                        raise ValueError("Incorrect route/letter contrast")

                    def margin(logits):
                        return logits[good] - logits[bad]

                    def at(left, right, site):
                        return {"pivot": aligned(left, right)[0],
                                "delimiter": left[1], "final": len(left[0]) - 1}[site]

                    def error(actual, expected):
                        return max(abs(actual[k] - expected[k]) for k in MAPPINGS)

                    scores = {}
                    for site in POSITIONS:
                        pos = at(enc, donor_enc, site)
                        source = src[pos]
                        target = donor[pos]
                        delta = target - source
                        norm = torch.linalg.vector_norm(delta)
                        random = torch.randn(source.shape, device="cpu", generator=rng)
                        if norm.item() > 0:
                            unit = delta / norm
                            random -= torch.dot(random, unit) * unit
                            random *= norm / torch.linalg.vector_norm(random)
                        else:
                            random.zero_()
                        sham_other = local[1 - pair, mapping, other_state][1]
                        sham_pos = at(sham[1], sham_other, site)
                        candidates = {"matched": target, "sham": sham[3][sham_pos], "random": source + random,
                                      "route_only": route_only[3][pos], "letter_only": letter_only[3][pos]}
                        scores[site] = {arm: margin(forward(enc, transplant=vector, position=pos)[0])
                                        for arm, vector in candidates.items()}
                    noise = by_pair[family, pair][mapping, state, "irrelevant"][1]
                    rows.append({"family": family, "pair": pair, "mapping": mapping, "state": state,
                        "base": margin(before), "irrelevant": margin(forward(noise)[0]), "sites": scores,
                        "no_op_error": error(forward(enc, transplant=src)[0], before),
                        "full_donor_error": error(forward(enc, transplant=donor)[0], donor_logits)})
        with (output / "progress.jsonl").open("a") as saved:
            saved.write(json.dumps(rows[-8:], allow_nan=False) + "\n")
        print(f"Measured family {family}, {len(rows)}/96 cases", flush=True)

    result = summarize(rows)
    receipt = {"model": MODEL, "revision": REVISION, "adapter_sha256": ADAPTER_SHA256, "site": SITE,
               "fixture_sha256": fixture_digest(), "lock_sha256": lock_sha, "dtype": "float32",
               "compute": "Intel N100, CPU, 2 threads", "torch": str(torch.__version__),
               "transformers": transformers.__version__, "summary": result, "rows": rows}
    with (output / "position-receipt.json").open("x") as f:
        json.dump(receipt, f, indent=2, allow_nan=False)
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("qualification", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--lock", type=Path, default=Path(__file__).with_name("CPU_LOCK.md"))
    args = p.parse_args()
    run(args.qualification, json.loads(Path("v2/manifest.json").read_text()), args.output, digest(args.lock))
