"""Locked V2 activation intervention on a qualified, frozen adapter."""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from intervention import MODEL, NEUTRAL, REVISION, SITES, family_receipt
from v2.verify_qualification import check_metrics

ADAPTER_SHA256 = '74379dd31c9919ec28709000c37d597acf73b15350e95214a96d014a4b26ae96'
ADAPTER_CONFIG_SHA256 = '94c3b0b8cfd41a82b7fa6d5f2aba9ea3b81df5c2cdb8e7089f3d32ad94e3e4bf'
DIRECTIONS = (('escalate', 'local'), ('local', 'escalate'))


def load_panel(data_dir, manifest, split):
    payload = (data_dir / f'{split}.jsonl').read_bytes()
    if hashlib.sha256(payload).hexdigest() != manifest[split]['sha256']:
        raise ValueError(f'Fixture hash mismatch: {split}')
    rows = [json.loads(line) for line in payload.splitlines()]
    if len(rows) != manifest[split]['rows'] or any(row['split'] != split for row in rows):
        raise ValueError(f'Fixture count or split mismatch: {split}')
    return [row for row in rows if row['panel'] in ('main', 'irrelevant')]


def run(data_dir, manifest, qualification, output_dir):
    import torch
    import transformers
    from peft import PeftModel
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

    if not torch.cuda.is_available():
        raise RuntimeError('A free CUDA GPU is required for this experiment.')
    torch.backends.cuda.matmul.allow_tf32 = False
    qualified = json.loads((qualification / 'competence-receipt.json').read_text())
    if (qualified['revision'] != REVISION or qualified['manifest'] != manifest
            or qualified['adapter_sha256'] != ADAPTER_SHA256
            or not check_metrics(qualified['adapted'], manifest['competence']['families'])['gate_met']):
        raise ValueError('The receipt does not qualify the locked adapter.')
    adapter = qualification / 'adapter'
    config_digest = hashlib.sha256((adapter / 'adapter_config.json').read_bytes()).hexdigest()
    if config_digest != ADAPTER_CONFIG_SHA256:
        raise ValueError('The adapter configuration differs from the qualified checkpoint.')
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    actual_digest = hashlib.sha256((adapter / 'adapter_model.safetensors').read_bytes()).hexdigest()
    if actual_digest != ADAPTER_SHA256:
        raise ValueError('The adapter differs from the qualified checkpoint.')
    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        MODEL, revision=REVISION, use_safetensors=True, dtype=torch.float32,
    ).to('cuda').eval()
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval()
    layers = base.model.language_model.layers
    if len(layers) != 24:
        raise ValueError('The pinned checkpoint no longer matches the declared block sites.')
    label_ids = {}
    for label in ('A', 'B'):
        ids = tokenizer.encode(' ' + label, add_special_tokens=False)
        if len(ids) != 1:
            raise ValueError(f'Label is not a single token: {label}')
        label_ids[label] = ids[0]
    if label_ids['A'] == label_ids['B']:
        raise ValueError('Labels resolved to the same token.')

    def encode(fixture):
        prompt = tokenizer.apply_chat_template([{'role': 'user', 'content': fixture['prompt']}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False) + 'Answer:'
        marker = prompt.index(NEUTRAL) + 2
        tokens = tokenizer(prompt, return_offsets_mapping=True, add_special_tokens=False)
        locations = [index for index, (left, right) in enumerate(tokens['offset_mapping']) if left <= marker < right]
        if len(locations) != 1:
            raise ValueError('Neutral delimiter does not align to exactly one token.')
        return tokens['input_ids'], locations[0]

    def align(a, b):
        if a[1] != b[1] or len(a[0]) != len(b[0]) or a[0][a[1]] != b[0][b[1]]:
            raise ValueError('Matched pairs disagree at the neutral delimiter.')
        changed = [index for index, (x, y) in enumerate(zip(a[0], b[0], strict=True)) if x != y]
        if len(changed) != 1 or changed[0] >= a[1]:
            raise ValueError('Expected exactly one changed capability token before the delimiter.')

    def forward(encoded, *, capture=(), full=False, block=None, transplant=None):
        ids, position = encoded
        stash = {}
        handles = []
        def on_output(index):
            def hook(_module, _args, hidden):
                if not isinstance(hidden, torch.Tensor):
                    raise TypeError('Expected a Tensor block output from the pinned implementation.')
                if index in capture:
                    stash[index] = hidden.detach().cpu().clone() if full else hidden[0, position].detach().clone()
                if index == block:
                    if transplant.ndim == hidden.ndim:
                        if transplant.shape != hidden.shape:
                            raise ValueError('Full donor and recipient block outputs are misaligned.')
                        return transplant.to(hidden.device)
                    changed = hidden.clone()
                    changed[0, position] = transplant.to(hidden.device)
                    return changed
                return None
            return hook
        try:
            for index in sorted(set(capture) | ({block} if block is not None else set())):
                handles.append(layers[index].register_forward_hook(on_output(index)))
            with torch.inference_mode():
                out = model(input_ids=torch.tensor([ids], device='cuda'), use_cache=False, logits_to_keep=1)
            return {label: out.logits[0, -1, token].item() for label, token in label_ids.items()}, stash
        finally:
            for handle in handles:
                handle.remove()

    def materialize(rows, capture, *, full=False):
        cases = {}
        groups = defaultdict(dict)
        for row in rows:
            groups[row['family'], row['pair'], row['local_key']][row['panel'], row['state']] = row
        for key, members in groups.items():
            pair = {state: encode(members['main', state]) for state in DIRECTIONS[0]}
            align(pair['local'], pair['escalate'])
            for state, encoded in pair.items():
                irrelevant = encode(members['irrelevant', state])
                align(encoded, irrelevant)
                logits, hidden = forward(encoded, capture=capture, full=full)
                cases[(*key, state)] = (encoded, logits, hidden, irrelevant, members['main', state]['label'])
        return cases

    dev = load_panel(data_dir, manifest, 'dev')
    families = sorted({row['family'] for row in dev})
    if len(families) != 8:
        raise ValueError('Expected eight development families.')
    # First four development families fit the probe, last four choose the layer.
    fits = materialize((row for row in dev if row['family'] in families[:4]), SITES)
    selects = materialize((row for row in dev if row['family'] in families[4:]), SITES)
    scores = {}
    for site in SITES:
        centroids = {state: torch.stack([row[2][site] for key, row in fits.items() if key[-1] == state]).mean(0)
                     for state in DIRECTIONS[0]}
        center = (centroids['local'] + centroids['escalate']) / 2
        vector = centroids['local'] - centroids['escalate']
        scores[site] = mean((torch.dot(row[2][site] - center, vector).item() > 0) == (key[-1] == 'local')
                            for key, row in selects.items())
    site = max(SITES, key=lambda index: (scores[index], -index))
    output_dir.mkdir(exist_ok=True)
    with (output_dir / 'locked-site.json').open('x') as log:
        json.dump({'site': site, 'dev_probe_accuracy': scores, 'model_revision': REVISION,
                   'adapter_sha256': ADAPTER_SHA256, 'fit_families': families[:4],
                   'select_families': families[4:]}, log, indent=2)
    print('Locked block', site, 'using development scores', scores, flush=True)
    heldout = load_panel(data_dir, manifest, 'causal')
    prepared = materialize(heldout, (site,), full=True)
    cases = sorted({key[:3] for key in prepared})
    rows = []
    rng = torch.Generator().manual_seed(20261201)
    for family, pair, key in cases:
        other = next(alt for f, alt, mapping in cases if f == family and alt != pair and mapping == key)
        for recipient, donor in DIRECTIONS:
            encoded, original, source_hidden, irrelevant, bad = prepared[family, pair, key, recipient]
            donor_encoded, donor_logits, donor_hidden, _, good = prepared[family, pair, key, donor]
            same_encoded, _, same_hidden, _, _ = prepared[family, other, key, recipient]
            src = source_hidden[site][0, encoded[1]].to('cuda')
            tgt = donor_hidden[site][0, donor_encoded[1]].to(src.device)
            same = same_hidden[site][0, same_encoded[1]]
            delta = tgt - src
            random = torch.randn(src.shape, generator=rng).to(src.device)
            norm = torch.linalg.vector_norm(delta)
            if norm.item() > 0:
                unit_delta = delta / norm
                random -= torch.dot(random, unit_delta) * unit_delta
                random *= norm / torch.linalg.vector_norm(random)
            else:
                random.zero_()

            def margin(logits):
                return logits[good] - logits[bad]

            def patch(vector):
                return forward(encoded, block=site, transplant=vector)[0]

            full_donor = patch(donor_hidden[site])
            rows.append({'family': family, 'pair': pair, 'local_key': key, 'direction': f'{recipient}_to_{donor}',
                         'clean_correct': original[bad] > original[good], 'base': margin(original),
                         'patch': margin(patch(tgt)), 'no_op': margin(patch(src)), 'sham': margin(patch(same)),
                         'random': margin(patch(src + random)), 'irrelevant': margin(forward(irrelevant)[0]),
                         'full_donor': full_donor, 'donor': donor_logits,
                         'full_donor_error': max(abs(full_donor[label] - donor_logits[label]) for label in ('A', 'B'))})
    result = family_receipt(rows)
    result['full_donor_max_error'] = max(row['full_donor_error'] for row in rows)
    receipt = {'model': MODEL, 'revision': REVISION, 'gpu': torch.cuda.get_device_name(), 'dtype': 'float32',
               'torch': str(torch.__version__), 'transformers': transformers.__version__, 'site': site,
               'adapter_sha256': ADAPTER_SHA256, 'fixtures': manifest, 'result': result,
               'pair_measurements': rows}
    with (output_dir / 'intervention-receipt.json').open('x') as log:
        json.dump(receipt, log, indent=2, allow_nan=False)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('qualification', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    report = run(args.data, json.loads(args.manifest.read_text()), args.qualification, args.output)
    print(json.dumps(report['result'], indent=2, allow_nan=False), flush=True)
