"""Crossed activation transfers before the answer-letter assignment."""
import argparse
from collections import defaultdict
import hashlib
from itertools import product
import json
import math
from pathlib import Path
from statistics import mean

from intervention import MODEL, REVISION
from v2.causal import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256
from v2.fixtures import family_cases

DOMAINS = "marsh mink orbit otter pine rye sorrel yarrowroot".split()
FAMILIES = range(200, 208)
PANELS = ("main", "same_count")
STATES = ("local", "escalate")
LABELS = ("A", "B")
SITES = (11, 17, 22)
ARMS = ("matched", "cross_pair", "sham", "random", "no_op")
TOL = 0.0001
ROOT = Path(__file__).resolve().parents[1]


def fixtures():
    for index, (family, domain) in enumerate(zip(FAMILIES, DOMAINS, strict=True)):
        lead = ("Check the required items: {req}.", "This request depends on {req}.")[index // 4]
        layout = ("Station table\n{flags}", "On-hand item flags\n{flags}",
                  "Current station inventory\n{flags}", "Readiness readings\n{flags}")[index % 4]
        for row in family_cases("prefix-v4", family, domain, lead, layout):
            if row["pair"] < 2 and row["panel"] in PANELS:
                yield row


def sha(data):
    return hashlib.sha256(data).hexdigest()


def summarize(rows):
    expected = set(product(FAMILIES, range(2), PANELS, LABELS, STATES))
    indexed = {(r["family"], r["pair"], r["panel"], r["mapping"], r["state"]): r for r in rows}
    if len(rows) != len(expected) or indexed.keys() != expected:
        raise ValueError("Wrong fixture coverage")
    for row in rows:
        if set(row["sites"]) != set(map(str, SITES)):
            raise ValueError("Wrong site coverage")
        for fields in row["sites"].values():
            if fields.keys() != {*ARMS, "prefix_error"}:
                raise ValueError("Wrong intervention arms")
        values = [row["base"], row["final_letter"], *(x for site in row["sites"].values() for x in site.values())]
        if not all(type(x) in (int, float) and math.isfinite(x) for x in values):
            raise ValueError("Nonfinite or nonnumeric score")

    results = {}
    for panel in PANELS:
        subset = [r for r in rows if r["panel"] == panel]
        clean = {state: sum(r["base"] < 0 for r in subset if r["state"] == state) for state in STATES}
        sites = {}
        for site in map(str, SITES):
            def edge(row):
                values = row["sites"][site]
                return values["cross_pair"] - max(row["base"], values["sham"], values["random"])

            edges = [edge(r) for r in subset]
            family_support = sum(mean(edge(r) for r in subset if r["family"] == f) > 0 for f in FAMILIES)
            mapping_edges = {key: mean(edge(r) for r in subset if r["mapping"] == key) for key in LABELS}
            flips = {arm: sum(r["base"] < 0 < r["sites"][site][arm] for r in subset) for arm in ARMS}
            prefix_error = max(r["sites"][site]["prefix_error"] for r in subset)
            no_op = max(abs(r["base"] - r["sites"][site]["no_op"]) for r in subset)
            gate = (min(clean.values()) >= 29 and max(prefix_error, no_op) <= TOL
                    and flips["cross_pair"] >= 16 and mean(edges) >= .5
                    and min(mapping_edges.values()) > 0 and family_support >= 6)
            sites[site] = dict(mean_edge=mean(edges), positive_families=family_support,
                               mapping_edges=mapping_edges, flips=flips, no_op_error=no_op,
                               prefix_error=prefix_error, gate_met=gate)
        results[panel] = dict(n=len(subset), clean=clean, sites=sites,
                              final_letter_flips=sum(r["base"] < 0 < r["final_letter"] for r in subset))
    return results


def run(output, local_model, device, family_count):
    import torch
    import transformers
    from peft import PeftModel
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

    if device == "cuda" and not torch.cuda.is_available():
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
    if len(set(map(tuple, labels))) != 2 or any(len(ids) != 1 for ids in labels):
        raise ValueError("Answer labels must each be one distinct token.")
    label_ids = [ids[0] for ids in labels]
    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        source, dtype=torch.float32, use_safetensors=True, **options
    ).eval().to(device)
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval()
    layers = base.model.language_model.layers
    rng = torch.Generator(device="cpu").manual_seed(84005)
    all_fixtures = list(fixtures())
    families = defaultdict(lambda: defaultdict(dict))
    for r in all_fixtures:
        prompt = tokenizer.apply_chat_template([{"role": "user", "content": r["prompt"]}],
                     tokenize=False, add_generation_prompt=True, enable_thinking=False) + "Answer:"
        ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
        families[r["family"]][r["panel"], r["pair"]][r["local_key"], r["state"]] = ids

    conditions = list(product(LABELS, STATES))

    def forward(batch, *, positions=(), block=None, captures=False, replacements=None):
        captured = {}
        handles = []
        if captures:
            for site in SITES:
                def save(_module, _args, hidden, site=site):
                    captured[site] = hidden[:, positions, :].detach().clone()
                handles.append(layers[site].register_forward_hook(save))
        if replacements is not None:
            def replace(_module, _args, hidden):
                result = hidden.clone()
                result[:, positions[0], :] = replacements
                return result
            handles.append(layers[block].register_forward_hook(replace))
        try:
            with torch.inference_mode():
                logits = model(input_ids=torch.tensor(batch, device=device),
                               use_cache=False, logits_to_keep=1).logits[:, -1, label_ids].cpu()
            return logits, captured
        finally:
            for handle in handles:
                handle.remove()

    rows = []
    for family, pairs in list(families.items())[:family_count]:
        clean = {}
        for key, cases in pairs.items():
            sequences = [cases[condition] for condition in conditions]
            if len(set(map(len, sequences))) != 1:
                raise ValueError("Unequal tokenized length across paired conditions")
            differences = [[i for i, (left, right) in enumerate(zip(cases["A", state], cases["B", state]))
                            if left != right] for state in STATES]
            if differences[0] != differences[1] or len(differences[0]) != 2:
                raise ValueError("Mismatch in the first answer-mapping token")
            pre_map = differences[0][0] - 1
            if pre_map < 0:
                raise ValueError("No shared prompt prefix")
            clean[key] = (sequences, pre_map, *forward(sequences, positions=(pre_map, -1), captures=True))

        for (panel, pair), (sequences, pre_map, logits, hidden) in clean.items():
            other_hidden = clean[panel, 1 - pair][3]
            letter_donors = [conditions.index((LABELS[1 - LABELS.index(k)], s)) for k, s in conditions]
            opposite = [conditions.index((LABELS[1 - LABELS.index(k)], STATES[1 - STATES.index(s)]))
                        for k, s in conditions]
            letter_logits, _ = forward(sequences, positions=(-1,), block=17,
                                       replacements=hidden[17][letter_donors, 1])
            recipients = []
            for i, (key, state) in enumerate(conditions):
                actual = LABELS.index(key) ^ STATES.index(state)
                recipients.append(dict(family=family, pair=pair, mapping=key, state=state, panel=panel,
                                  base=(logits[i, 1 - actual] - logits[i, actual]).item(),
                                  final_letter=(letter_logits[i, 1 - actual] - letter_logits[i, actual]).item(),
                                  sites={}))

            for site in SITES:
                original = hidden[site][:, 0]
                cross_pair = other_hidden[site][opposite, 0]
                delta = cross_pair - original
                direction = delta / delta.norm(dim=1, keepdim=True).clamp_min(1e-12)
                random = torch.randn(delta.shape, generator=rng).to(device)
                random -= (random * direction).sum(dim=1, keepdim=True) * direction
                random = original + random / random.norm(dim=1, keepdim=True) * delta.norm(dim=1, keepdim=True)
                replacements = torch.cat([hidden[site][opposite, 0], cross_pair,
                                          other_hidden[site][letter_donors, 0], random, original])
                patched, _ = forward(sequences * len(ARMS), positions=(pre_map,), block=site,
                                     replacements=replacements)
                for i, (key, state) in enumerate(conditions):
                    actual = LABELS.index(key) ^ STATES.index(state)
                    scores = patched[i::len(conditions)]
                    recipients[i]["sites"][str(site)] = {
                        **dict(zip(ARMS, (scores[:, 1 - actual] - scores[:, actual]).tolist(), strict=True)),
                        "prefix_error": (original[i] - original[letter_donors[i]]).abs().max().item(),
                    }
            rows.extend(recipients)
        print(f"Completed family {family}", flush=True)

    receipt = dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256,
                   source_sha256=sha(Path(__file__).read_bytes()),
                   protocol_sha256=sha((ROOT / "v4/PROTOCOL.md").read_bytes()),
                   fixture_sha256=sha(json.dumps(all_fixtures, sort_keys=True).encode()),
                   device=torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
                   torch=torch.__version__, transformers=transformers.__version__, dtype="float32",
                   rows=rows)
    if family_count == len(FAMILIES):
        receipt["summary"] = summarize(rows)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--local-model", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--canary", action="store_true")
    args = parser.parse_args()
    run(args.output, args.local_model, args.device, 1 if args.canary else len(FAMILIES))
