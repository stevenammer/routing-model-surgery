"""Recheck the V2 qualification receipt without machine learning dependencies."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


def check_metrics(metrics, families):
    groups = metrics['correct_and_total']
    expected = {f'{panel}/{state}/{key}' for panel in ('main', 'same_count', 'irrelevant')
                for state in ('local', 'escalate') for key in ('A', 'B')}
    if set(groups) != expected:
        raise ValueError('Expected exactly one count for each panel, route and key.')
    total = families * 8
    for correct, observed in groups.values():
        if type(correct) is not int or observed != total or not 0 <= correct <= observed:
            raise ValueError('Wrong panel denominator or invalid count.')
    paired, pairs = metrics['complete_pairs_correct_and_total']
    flipped, flips = metrics['irrelevant_changed_and_total']
    if pairs != total * 2 or flips != total * 4 or not 0 <= paired <= pairs or not 0 <= flipped <= flips:
        raise ValueError('Wrong paired or irrelevant denominator.')
    lower, upper = 0, 0
    for key in ('A', 'B'):
        n_local, _ = groups[f'main/local/{key}']
        n_escalate, _ = groups[f'main/escalate/{key}']
        # In total, the intersection of two correctness sets must obey these bounds.
        lower += max(0, n_local + n_escalate - total)
        upper += min(n_local, n_escalate)
    if not lower <= paired <= upper:
        raise ValueError('Paired accuracy contradicts marginal counts.')
    passed = (all(correct >= math.ceil(.90 * observed) for group, (correct, observed) in groups.items()
                  if group.startswith(('main/', 'same_count/')))
              and paired >= math.ceil(.85 * pairs) and flipped <= math.floor(.05 * flips))
    if passed is not metrics['gate_met']:
        raise ValueError('Recomputed qualification gate disagrees with the receipt.')
    return {'gate_met': passed, 'paired_accuracy': paired / pairs, 'irrelevant_flip_rate': flipped / flips,
            'minimum_main_accuracy': min(c / n for g, (c, n) in groups.items() if g.startswith('main/')),
            'minimum_same_count_accuracy': min(c / n for g, (c, n) in groups.items() if g.startswith('same_count/'))}


def check_adapter(weights, integrity, unique_train_prompts):
    if not isinstance(integrity, dict):
        raise ValueError('Training integrity receipt is missing.')
    expected_steps = 2 * ((unique_train_prompts + 7) // 8)
    if integrity['optimizer_steps'] != expected_steps or not 1 <= integrity['first_nonzero_b'] <= 12:
        raise ValueError('Training did not record its declared optimizer updates.')
    for key, threshold in (('first_grad_norm', 0), ('sentinel_max_delta', 1e-5)):
        value = integrity[key]
        if not math.isfinite(value) or value <= threshold:
            raise ValueError(f'Training integrity check failed: {key}')
    header_size = struct.unpack_from('<Q', weights)[0]
    payload_start = 8 + header_size
    header = json.loads(weights[8:payload_start])
    b_factors = {name: meta for name, meta in header.items() if name.endswith('.lora_B.weight')}
    if len(b_factors) != 12:
        raise ValueError('Expected twelve saved LoRA B factors.')
    changed = 0
    for name, meta in b_factors.items():
        start, end = meta['data_offsets']
        if '.language_model.' not in name or meta['dtype'] != 'F32' or not 0 <= start < end <= len(weights) - payload_start:
            raise ValueError('Unexpected LoRA B placement or encoding.')
        values = [value for (value,) in struct.iter_unpack('<f', weights[payload_start+start:payload_start+end])]
        if not all(map(math.isfinite, values)):
            raise ValueError('Nonfinite coefficient in a saved LoRA B factor.')
        changed += any(value != 0 for value in values)
    if not changed:
        raise ValueError('The saved LoRA B factors are all zero.')
    return changed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('manifest', type=Path)
    args = p.parse_args()
    receipt = json.loads((args.output / 'competence-receipt.json').read_text())
    manifest = json.loads(args.manifest.read_text())
    if receipt['manifest'] != manifest or receipt['revision'] != '2fc06364715b967f1860aea9cf38778875588b17':
        raise ValueError('Manifest or base revision changed.')
    if (receipt['rank'], receipt['seed'], receipt['epochs'], receipt['batch']) != (8, 20261202, 2, 8):
        raise ValueError('Training protocol changed.')
    if len(receipt['training_history']) != 2:
        raise ValueError('Both fixed training epochs must be reported.')
    for epoch, metrics in enumerate(receipt['training_history'], 1):
        if metrics['epoch'] != epoch or not math.isfinite(metrics['mean_loss']):
            raise ValueError('Invalid training epoch evidence.')
        check_metrics(metrics['dev'], manifest['dev']['families'])
    adapter = args.output / 'adapter'
    weights = (adapter / 'adapter_model.safetensors').read_bytes()
    if hashlib.sha256(weights).hexdigest() != receipt['adapter_sha256']:
        raise ValueError('Adapter hash differs from the frozen run receipt.')
    config = json.loads((adapter / 'adapter_config.json').read_text())
    if config['r'] != 8 or set(config['target_modules']) != {'q_proj', 'v_proj'}:
        raise ValueError('Adapter metadata disagrees with the intervention target.')
    summary = {name: check_metrics(receipt[name], manifest['competence']['families'])
               for name in ('adapted', 'original')}
    summary['nonzero_b_factors'] = check_adapter(weights, receipt.get('training_integrity'), receipt['unique_train_prompts'])
    summary['adapter_sha256'] = receipt['adapter_sha256']
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
