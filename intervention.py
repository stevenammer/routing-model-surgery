"""Frozen Qwen routing intervention. Load no private examples or external inference service."""
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

MODEL = 'Qwen/Qwen3.5-0.8B'
REVISION = '2fc06364715b967f1860aea9cf38778875588b17'
SITES = (5, 11, 17)  # zero-indexed block outputs
NEUTRAL = '\n---\n'
DIRECTIONS = (('unavailable', 'available'), ('available', 'unavailable'))


def load_frozen(path, spec):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != spec['sha256']:
        raise ValueError(f'Fixture hash mismatch: {path.name}')
    result = json.loads(content)
    if len(result) != spec['paired_cases']:
        raise ValueError(f'Fixture count mismatch: {path.name}')
    return result


def family_receipt(rows):
    families = defaultdict(list)
    directions = defaultdict(list)
    for row in rows:
        edge = row['patch'] - max(row['base'], row['sham'], row['random'])
        families[row['family']].append(edge)
        directions[row['direction']].append(row)
    edges = {family: mean(values) for family, values in families.items()}
    direction_stats = {
        direction: {'clean_accuracy': mean(row['clean_correct'] for row in members),
                    'mean_edge': mean(row['patch'] - max(row['base'], row['sham'], row['random']) for row in members)}
        for direction, members in directions.items()
    }
    output = {'family_edges': edges, 'mean_family_edge': mean(edges.values()),
              'positive_families': sum(edge > 0 for edge in edges.values()),
              'direction_stats': direction_stats,
              'no_op_max_error': max(abs(row['no_op'] - row['base']) for row in rows),
              'irrelevant_abs_shift': mean(abs(row['irrelevant'] - row['base']) for row in rows),
              'irrelevant_decision_flips': sum((row['irrelevant'] > 0) != (row['base'] > 0) for row in rows),
              'decision_flips_toward_donor': sum(row['base'] < 0 < row['patch'] for row in rows),
              'decision_flips_away_from_donor': sum(row['patch'] < 0 < row['base'] for row in rows)}
    output['research_gate_met'] = (
        len(edges) == 16 and output['positive_families'] >= 12 and output['mean_family_edge'] >= .5
        and len(direction_stats) == 2
        and all(stat['clean_accuracy'] >= .75 and stat['mean_edge'] > 0 for stat in direction_stats.values())
        and output['no_op_max_error'] <= 1e-4
        and output['irrelevant_decision_flips'] <= output['decision_flips_toward_donor'] / 4
    )
    return output


def run(data_dir, manifest, output_dir):
    import torch
    import transformers
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

    if not torch.cuda.is_available():
        raise RuntimeError('A free Colab GPU is required for this experiment.')
    torch.backends.cuda.matmul.allow_tf32 = False
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    model = Qwen3_5ForConditionalGeneration.from_pretrained(
        MODEL, revision=REVISION, use_safetensors=True, dtype=torch.float32,
    ).to('cuda').eval()
    layers = model.model.language_model.layers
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

    def forward(encoded, *, capture=(), block=None, transplant=None):
        ids, position = encoded
        stash = {}
        handles = []
        def on_output(index):
            def hook(_module, _args, hidden):
                if not isinstance(hidden, torch.Tensor):
                    raise TypeError('Expected a Tensor block output from the pinned implementation.')
                if index in capture:
                    stash[index] = hidden[0, position].detach().clone()
                if index == block:
                    changed = hidden.clone()
                    changed[0, position] = transplant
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

    def materialize(cases, capture):
        results = {}
        for case in cases:
            paired = {state: encode(case[state]) for state in DIRECTIONS[0]}
            align(paired['available'], paired['unavailable'])
            for state, encoded in paired.items():
                irrelevant = encode(case['irrelevant'][state])
                align(encoded, irrelevant)
                logits, hidden = forward(encoded, capture=capture)
                results[case['family'], case['pair'], state] = (encoded, logits, hidden, irrelevant)
        return results

    # Probe training and layer selection use different families. Target is capability, not the A/B letter.
    fits = materialize(load_frozen(data_dir / 'probe_fit.json', manifest['probe_fit']), SITES)
    selects = materialize(load_frozen(data_dir / 'layer_select.json', manifest['layer_select']), SITES)
    scores = {}
    for site in SITES:
        centroids = {state: torch.stack([row[2][site] for key, row in fits.items() if key[2] == state]).mean(0)
                     for state in DIRECTIONS[0]}
        center = (centroids['available'] + centroids['unavailable']) / 2
        vector = centroids['available'] - centroids['unavailable']
        scores[site] = mean((torch.dot(row[2][site] - center, vector).item() > 0) == (key[2] == 'available')
                            for key, row in selects.items())
    site = max(SITES, key=lambda index: (scores[index], -index))
    output_dir.mkdir(exist_ok=True)
    # Do not open the held-out manifest until the selected intervention site has a receipt.
    with (output_dir / 'locked-site.json').open('x') as log:
        json.dump({'site': site, 'dev_probe_accuracy': scores, 'model_revision': REVISION}, log, indent=2)
    heldout = load_frozen(data_dir / 'heldout.json', manifest['heldout'])
    prepared = materialize(heldout, (site,))
    rows = []
    rng = torch.Generator().manual_seed(20261201)
    for case in heldout:
        family, pair = case['family'], case['pair']
        other = next(candidate['pair'] for candidate in heldout if candidate['family'] == family
                     and candidate['pair'] != pair and candidate['mapping'] == case['mapping'])
        for recipient, donor in DIRECTIONS:
            encoded, base, source_h, irrelevant = prepared[family, pair, recipient]
            _, _, donor_h, _ = prepared[family, pair, donor]
            _, _, same_label_h, _ = prepared[family, other, recipient]
            src, tgt = source_h[site], donor_h[site]
            delta = tgt - src
            random = torch.randn(src.shape, generator=rng).to(src.device)
            if torch.linalg.vector_norm(delta).item() > 0:
                unit_delta = delta / torch.linalg.vector_norm(delta)
                random -= torch.dot(random, unit_delta) * unit_delta
                random *= torch.linalg.vector_norm(delta) / torch.linalg.vector_norm(random)
            else:
                random.zero_()
            good, bad = case[donor]['label'], case[recipient]['label']
            def margin(logits):
                return logits[good] - logits[bad]
            def patch(vector):
                return margin(forward(encoded, block=site, transplant=vector)[0])
            rows.append({'family': family, 'pair': pair, 'direction': f'{recipient}_to_{donor}',
                         'clean_correct': base[bad] > base[good], 'base': margin(base),
                         'patch': patch(tgt), 'no_op': patch(src), 'sham': patch(same_label_h[site]),
                         'random': patch(src + random), 'irrelevant': margin(forward(irrelevant)[0])})
    receipt = {'model': MODEL, 'revision': REVISION, 'gpu': torch.cuda.get_device_name(), 'dtype': 'float32',
               'torch': str(torch.__version__), 'transformers': transformers.__version__, 'site': site,
               'fixtures': manifest, 'result': family_receipt(rows), 'pair_measurements': rows}
    with (output_dir / 'intervention-receipt.json').open('x') as log:
        json.dump(receipt, log, indent=2, allow_nan=False)
    return receipt
