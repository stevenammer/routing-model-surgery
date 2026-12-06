"""Measure temporary multi-position route edits before the answer mapping."""
import argparse
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
from statistics import mean

from v2.fixtures import family_cases
from v4.prefix import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256, LABELS, MODEL, REVISION, ROOT, STATES, sha

FAMILIES = range(300, 308)
DOMAINS = "alder brook crane dingo egret fawn grotto hare".split()
SITES = (0, 5, 11, 17)
SPANS = ("facts", "post_facts", "joint")
ARMS = ("matched", "cross_pair", "sham", "random", "no_op")


def fixtures():
    for index, (family, domain) in enumerate(zip(FAMILIES, DOMAINS, strict=True)):
        lead = ("This delivery needs {req}.", "The order lists {req} as necessary.")[index // 4]
        layout = ("Depot inventory\n{flags}", "Shift resources\n{flags}",
                  "Parts on hand\n{flags}", "Live asset readings\n{flags}")[index % 4]
        for row in family_cases("joint-v5", family, domain, lead, layout):
            if row["pair"] < 2 and row["panel"] == "same_count":
                yield row


def summarize(rows):
    import math
    expected = set(product(FAMILIES, range(2), LABELS, STATES))
    observed = {(r["family"], r["pair"], r["mapping"], r["state"]) for r in rows}
    if len(rows) != len(expected) or observed != expected:
        raise ValueError("Incomplete, duplicated, or unexpected case coverage")
    for r in rows:
        if set(r["sites"]) != set(map(str, SITES)):
            raise ValueError("Unexpected block coverage")
        if any(spans.keys() != set(SPANS) for spans in r["sites"].values()):
            raise ValueError("Unexpected span coverage")
        arms = [a for site in r["sites"].values() for a in site.values()]
        if any(a.keys() != set(ARMS) for a in arms):
            raise ValueError("Unexpected arm coverage")
        if not all(type(x) in (int, float) and math.isfinite(x) for x in
                   [r["base"], r["final_letter"], r["oracle"], *(x for a in arms for x in a.values())]):
            raise ValueError("Invalid score")
    clean = {s: sum(r["base"] < 0 for r in rows if r["state"] == s) for s in STATES}
    reports = {}
    for site in map(str, SITES):
        reports[site] = {}
        for span in SPANS:
            def scores(r):
                return r["sites"][site][span]

            def edge(r):
                s = scores(r)
                return s["cross_pair"] - max(r["base"], s["sham"], s["random"])

            flips = {arm: sum(r["base"] < 0 < scores(r)[arm] for r in rows) for arm in ARMS}
            error = max(abs(r["base"] - scores(r)["no_op"]) for r in rows)
            families = sum(mean(edge(r) for r in rows if r["family"] == f) > 0 for f in FAMILIES)
            mappings = {key: mean(edge(r) for r in rows if r["mapping"] == key) for key in LABELS}
            average = mean(map(edge, rows))
            gate = (min(clean.values()) >= 29 and error <= .0002 and flips["cross_pair"] >= 16
                    and average >= .5 and min(mappings.values()) > 0 and families >= 6)
            reports[site][span] = dict(flips=flips, no_op_error=error, positive_families=families,
                                       mean_edge=average, mapping_edges=mappings, gate_met=gate)
    return dict(clean=clean, n=len(rows), sites=reports,
                oracle_flips=sum(r["base"] < 0 < r["oracle"] for r in rows),
                final_letter_flips=sum(r["base"] < 0 < r["final_letter"] for r in rows))


def encode(tokenizer, row):
    prompt = tokenizer.apply_chat_template([{"role": "user", "content": row["prompt"]}],
                 tokenize=False, add_generation_prompt=True, enable_thinking=False) + "Answer:"
    tokenized = tokenizer(prompt, add_special_tokens=False, return_offsets_mapping=True)
    by_role = (row["pivot"], row["distractor"],
               next(f for f in row["required"] if f != row["pivot"]),
               next(f for f in row["flags"] if f not in {*row["required"], row["distractor"]}))
    flag_positions = []
    for flag in by_role:
        number = prompt.index(f"{flag}: ") + len(flag) + 2
        marker = [i for i, (left, right) in enumerate(tokenized["offset_mapping"]) if left <= number < right]
        if len(marker) != 1:
            raise ValueError("Flag value must align to one token")
        flag_positions.append(marker[0])
    return tokenized["input_ids"], flag_positions


def run(output, local_model, device, check_tokens):
    import torch
    import transformers
    from peft import PeftModel
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    if device == "cuda" and not check_tokens and not torch.cuda.is_available():
        raise RuntimeError("Allocate a CUDA GPU before running.")
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    adapter = ROOT / "results/v2/qualification/adapter"
    for name, digest in (("adapter_config.json", ADAPTER_CONFIG_SHA256),
                         ("adapter_model.safetensors", ADAPTER_SHA256)):
        if sha((adapter / name).read_bytes()) != digest:
            raise ValueError(f"Checkpoint changed: {name}")
    source = str(local_model) if local_model else MODEL
    options = {"local_files_only": True} if local_model else {"revision": REVISION}
    tokenizer = AutoTokenizer.from_pretrained(source, trust_remote_code=False, **options)
    labels = [tokenizer.encode(" " + label, add_special_tokens=False) for label in LABELS]
    if any(len(ids) != 1 for ids in labels) or labels[0] == labels[1]:
        raise ValueError("A/B labels must be distinct single tokens")
    label_ids = [x[0] for x in labels]
    originals = list(fixtures())
    grouped = defaultdict(dict)
    for row in originals:
        grouped[row["family"], row["pair"]][row["local_key"], row["state"]] = row
    prepared = {}
    conditions = list(product(LABELS, STATES))
    for group, rows in grouped.items():
        if len(rows) != 4 or len({sum(r["flags"].values()) for r in rows.values()}) != 1:
            raise ValueError("Malformed equal-count pair")
        sequences, roles = zip(*(encode(tokenizer, rows[key]) for key in conditions), strict=True)
        if len({len(s) for s in sequences}) != 1 or any(role != roles[0] for role in roles):
            raise ValueError("Unequal tokens or flag positions")
        flags = roles[0]
        differences = lambda i, j: [k for k, (a, b) in enumerate(zip(sequences[i], sequences[j])) if a != b]
        mapping = differences(0, 2)
        if mapping != differences(1, 3) or len(mapping) != 2:
            raise ValueError("Unexpected mapping difference")
        if set(differences(0, 1)) != set(flags[:2]) or set(differences(2, 3)) != set(flags[:2]):
            raise ValueError("Factual counterfactual must change just pivot and distractor")
        post = list(range(max(flags) + 1, mapping[0]))
        if not post:
            raise ValueError("Empty post-fact span")
        prepared[group] = (list(sequences), flags, post)
    for family in FAMILIES:
        if len(prepared[family, 0][2]) != len(prepared[family, 1][2]):
            raise ValueError("Unequal post-fact span across donor pairs")
    if check_tokens:
        print(f"Verified input tokens for {len(originals)} cases.")
        return

    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        source, dtype=torch.float32, use_safetensors=True, **options
    ).eval().to(device)
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval()
    layers = base.model.language_model.layers
    rng = torch.Generator(device="cpu").manual_seed(85005)
    mapping_donor = [2, 3, 0, 1]
    opposite_donor = [3, 2, 1, 0]
    opposite_same_mapping = [1, 0, 3, 2]

    def forward(batch, positions=(), capture=False, block=None, edit=None):
        hidden = {}
        handles = []
        if capture:
            for site in SITES:
                def save(_module, _args, output, site=site):
                    hidden[site] = output[:, positions, :].detach().clone()
                handles.append(layers[site].register_forward_hook(save))
        if edit is not None:
            def add(_module, _args, output):
                patched = output.clone()
                patched[:, positions, :] += edit
                return patched
            handles.append(layers[block].register_forward_hook(add))
        try:
            with torch.inference_mode():
                logits = model(input_ids=torch.tensor(batch, device=device),
                               use_cache=False, logits_to_keep=1).logits[:, -1, label_ids].cpu()
            return logits, hidden
        finally:
            for handle in handles:
                handle.remove()

    def rescale(delta, target):
        shape = [-1, 1, 1]
        return delta * (target / delta.flatten(1).norm(dim=1).clamp_min(1e-12)).reshape(shape)

    rows = []
    for family in FAMILIES:
        clean = {}
        for pair in range(2):
            sequences, flags, post = prepared[family, pair]
            clean[pair] = forward(sequences, flags + post + [-1], capture=True)
        for pair in range(2):
            sequences, flags, post = prepared[family, pair]
            logits, hidden = clean[pair]
            other = clean[1 - pair][1]
            original_final = hidden[17][:, -1:]
            letters, _ = forward(sequences, [-1], block=17,
                                 edit=original_final[mapping_donor] - original_final)
            recipients = []
            for i, (key, state) in enumerate(conditions):
                correct = LABELS.index(key) ^ STATES.index(state)
                margin = lambda v: (v[1 - correct] - v[correct]).item()
                recipients.append(dict(family=family, pair=pair, mapping=key, state=state,
                                       base=margin(logits[i]), oracle=margin(logits[opposite_same_mapping[i]]),
                                       final_letter=margin(letters[i]), sites={}))
            for site in SITES:
                for span, positions, slc in (("facts", flags, slice(0, len(flags))),
                                             ("post_facts", post, slice(len(flags), -1)),
                                             ("joint", flags + post, slice(0, -1))):
                    original = hidden[site][:, slc]
                    different = other[site][:, slc]
                    cross = different[opposite_donor] - different[mapping_donor]
                    matched = original[opposite_donor] - original[mapping_donor]
                    sham = different[mapping_donor] - original[mapping_donor]
                    norm = cross.flatten(1).norm(dim=1)
                    flat = cross.flatten(1)
                    direction = flat / norm.clamp_min(1e-12)[:, None]
                    random = torch.randn(flat.shape, generator=rng).to(device)
                    random -= (random * direction).sum(dim=1, keepdim=True) * direction
                    batch = torch.cat((matched, cross, rescale(sham, norm), rescale(random.reshape_as(cross), norm),
                                       torch.zeros_like(cross)))
                    results, _ = forward(sequences * len(ARMS), positions, block=site, edit=batch)
                    for i, (key, state) in enumerate(conditions):
                        correct = LABELS.index(key) ^ STATES.index(state)
                        part = results[i::len(conditions)]
                        recipients[i]["sites"].setdefault(str(site), {})[span] = dict(
                            zip(ARMS, (part[:, 1 - correct] - part[:, correct]).tolist(), strict=True))
            rows.extend(recipients)
        print(f"Completed family {family}", flush=True)

    receipt = dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256,
                   source_sha256=sha(Path(__file__).read_bytes()),
                   protocol_sha256=sha((ROOT / "v5/PROTOCOL.md").read_bytes()),
                   fixture_sha256=sha(json.dumps(originals, sort_keys=True).encode()),
                   device=torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
                   torch=torch.__version__, transformers=transformers.__version__, dtype="float32",
                   rows=rows, summary=summarize(rows))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--local-model", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--check-tokens", action="store_true")
    args = parser.parse_args()
    run(args.output, args.local_model, args.device, args.check_tokens)
