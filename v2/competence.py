"""Train one synthetic next-letter LoRA and check the frozen competency gate."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import random

MODEL = 'Qwen/Qwen3.5-0.8B'
REVISION = '2fc06364715b967f1860aea9cf38778875588b17'
SEED = 20261202
EPOCHS = 2
BATCH = 8
LEARNING_RATE = 0.0003


def read_split(data_dir, manifest, split):
    if split not in {'train', 'dev', 'competence'}:
        raise ValueError('The competence runner never opens the causal holdout.')
    data = (data_dir / f'{split}.jsonl').read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest[split]['sha256']:
        raise ValueError(f'Frozen fixture hash mismatch for {split}')
    rows = [json.loads(line) for line in data.splitlines()]
    if len(rows) != manifest[split]['rows'] or any(row['split'] != split for row in rows):
        raise ValueError(f'Frozen fixture count or split mismatch for {split}')
    return rows


def score(rows, margins):
    indexed = {}
    counts = defaultdict(lambda: [0, 0])
    for row, margin in zip(rows, margins, strict=True):
        if not math.isfinite(margin):
            raise ValueError('Nonfinite score')
        guess = 'A' if margin > 0 else 'B' if margin < 0 else None
        group = row['panel'], row['state'], row['local_key']
        item = counts[group]
        item[0] += int(guess == row['label'])
        item[1] += 1
        key = (row['family'], row['pair'], row['local_key'], row['panel'], row['state'])
        if key in indexed:
            raise ValueError('Duplicate score')
        indexed[key] = guess, row['label']
    groups = {(panel, state, key) for panel in ('main', 'same_count', 'irrelevant')
              for state in ('local', 'escalate') for key in ('A', 'B')}
    if set(counts) != groups or len(set(item[1] for item in counts.values())) != 1:
        raise ValueError('Incomplete or unbalanced panels')
    pairs = [(family, pair, key) for family, pair, key, panel, state in indexed
             if panel == 'main' and state == 'local']
    paired_correct = sum(all(indexed[family, pair, key, 'main', state][0]
                             == indexed[family, pair, key, 'main', state][1]
                             for state in ('local', 'escalate'))
                         for family, pair, key in pairs)
    irrelevant_changed = sum(indexed[family, pair, key, 'main', state][0]
                             != indexed[family, pair, key, 'irrelevant', state][0]
                             for family, pair, key in pairs for state in ('local', 'escalate'))
    return {
        'correct_and_total': {'/'.join(k): value for k, value in sorted(counts.items())},
        'complete_pairs_correct_and_total': [paired_correct, len(pairs)],
        'irrelevant_changed_and_total': [irrelevant_changed, 2 * len(pairs)],
        'gate_met': (all(10 * correct >= 9 * total for (panel, _, _), (correct, total) in counts.items()
                         if panel in ('main', 'same_count'))
                     and 100 * paired_correct >= 85 * len(pairs)
                     and 100 * irrelevant_changed <= 5 * 2 * len(pairs)),
    }


def run(data_dir, manifest, out, *, canary=False):
    import peft
    import torch
    import transformers
    from peft import LoraConfig, get_peft_model
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration

    if not torch.cuda.is_available():
        raise RuntimeError('One GPU is required for adapter training.')
    torch.manual_seed(SEED)
    torch.backends.cuda.matmul.allow_tf32 = False
    rng = random.Random(SEED)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    tokenizer.padding_side = 'left'
    labels = [tokenizer.encode(' ' + label, add_special_tokens=False) for label in ('A', 'B')]
    if any(len(ids) != 1 for ids in labels) or labels[0] == labels[1]:
        raise ValueError('The A/B readouts must be distinct single tokens.')
    label_ids = [ids[0] for ids in labels]
    base = Qwen3_5ForConditionalGeneration.from_pretrained(
        MODEL, revision=REVISION, use_safetensors=True, dtype=torch.float32,
    ).to('cuda')
    lora = LoraConfig(r=8, lora_alpha=16, lora_dropout=0, bias='none', target_modules=['q_proj', 'v_proj'])
    model = get_peft_model(base, lora)
    trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
    if not trainable or not all('lora_' in name for name, param in model.named_parameters() if param.requires_grad):
        raise RuntimeError('Expected only the declared LoRA parameters to be trainable.')
    optimizer = torch.optim.AdamW(trainable, lr=LEARNING_RATE, weight_decay=0.01)
    b_factors = [(name, param) for name, param in model.named_parameters()
                 if param.requires_grad and '.lora_B.' in name]
    if len(b_factors) != 12 or any('.language_model.' not in name for name, _ in b_factors):
        raise RuntimeError('Expected twelve B factors in the language model.')
    if any(torch.count_nonzero(param).item() for _, param in b_factors):
        raise RuntimeError('The adapter must start with zero B factors.')

    def tokenize(row):
        text = tokenizer.apply_chat_template([{'role': 'user', 'content': row['prompt']}], tokenize=False,
                                             add_generation_prompt=True, enable_thinking=False) + 'Answer:'
        return tokenizer(text, add_special_tokens=False)['input_ids']

    def batches(rows, *, shuffle=False):
        indices = list(range(len(rows)))
        if shuffle:
            rng.shuffle(indices)
        for start in range(0, len(indices), BATCH):
            yield [rows[index] for index in indices[start:start + BATCH]]

    def logits_for(batch):
        inputs = tokenizer.pad([{'input_ids': ids} for _, ids in batch], padding=True, return_tensors='pt').to('cuda')
        return model(**inputs, use_cache=False, logits_to_keep=1).logits[:, -1, label_ids].float()

    def encode(split):
        return [(row, tokenize(row)) for row in read_split(data_dir, manifest, split)]

    def evaluate(items):
        model.eval()
        scores = []
        with torch.inference_mode():
            for batch in batches(items):
                logits = logits_for(batch)
                scores.extend((logits[:, 0] - logits[:, 1]).cpu().tolist())
        return score([row for row, _ in items], scores)

    # Duplicate prompts across training panels do not increase their weight.
    training = list({row['prompt']: (row, ids) for row, ids in encode('train')}.values())
    if canary:
        batch = [example for key in ('A', 'B') for state in ('local', 'escalate')
                 for example in [item for item in training if item[0]['panel'] == 'main'
                                 and item[0]['local_key'] == key and item[0]['state'] == state][:2]]
        if len(batch) != BATCH:
            raise RuntimeError('The canary requires eight balanced training-only examples.')
        targets = torch.tensor([0 if row['label'] == 'A' else 1 for row, _ in batch], device='cuda')
        def loss_on_batch():
            return torch.nn.functional.cross_entropy(logits_for(batch), targets)
        model.eval()
        with torch.inference_mode():
            initial = loss_on_batch().item()
        model.train()
        first = None
        for step in range(12):
            optimizer.zero_grad(set_to_none=True)
            loss_on_batch().backward()
            norm = torch.nn.utils.clip_grad_norm_(trainable, 1.0, error_if_nonfinite=True).item()
            gradients = [param.grad for _, param in b_factors]
            if not step:
                first = {'gradient_norm': norm,
                         'missing_b_gradients': sum(grad is None for grad in gradients),
                         'nonzero_b_gradients': sum(grad is not None and bool(torch.count_nonzero(grad).item())
                                                    for grad in gradients)}
                if not first['nonzero_b_gradients']:
                    raise RuntimeError(f'No connected nonzero B gradient: {first}')
            optimizer.step()
            if not step:
                first['changed_b_matrices'] = sum(bool(torch.count_nonzero(param).item()) for _, param in b_factors)
                first['adam_steps'] = max(int(optimizer.state[param]['step'].item()) for _, param in b_factors
                                          if param in optimizer.state)
                if not first['changed_b_matrices'] or first['adam_steps'] != 1:
                    raise RuntimeError(f'First optimizer update failed: {first}')
        model.eval()
        with torch.inference_mode():
            final = loss_on_batch().item()
            enabled = logits_for(batch)
            with model.disable_adapter():
                disabled = logits_for(batch)
        delta = (enabled - disabled).abs().max().item()
        result = {'initial_loss': initial, 'final_loss': final, 'max_logit_delta': delta,
                  'first_step': first, 'steps': 12, 'train_rows': len(batch), 'revision': REVISION,
                  'training_sha256': manifest['train']['sha256'], 'gpu': torch.cuda.get_device_name(),
                  'passed': all(map(math.isfinite, (initial, final, delta))) and final < initial and delta > 1e-5}
        out.mkdir(parents=True, exist_ok=True)
        (out / 'canary-receipt.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
        return result
    dev = encode('dev')
    history = []
    optimizer_steps = 0
    first_grad_norm = None
    first_nonzero_b = None
    for epoch in range(EPOCHS):
        model.train()
        losses = []
        for batch in batches(training, shuffle=True):
            optimizer.zero_grad(set_to_none=True)
            targets = torch.tensor([0 if row['label'] == 'A' else 1 for row, _ in batch], device='cuda')
            logits = logits_for(batch)
            loss = torch.nn.functional.cross_entropy(logits, targets)
            if not torch.isfinite(loss):
                raise RuntimeError('Nonfinite training loss.')
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(trainable, 1.0, error_if_nonfinite=True)
            if not optimizer_steps:
                first_grad_norm = norm.item()
                if first_grad_norm <= 0:
                    raise RuntimeError('The first training batch has no adapter gradient.')
            optimizer.step()
            optimizer_steps += 1
            if optimizer_steps == 1:
                first_nonzero_b = sum(bool(torch.count_nonzero(param).item()) for _, param in b_factors)
                if not first_nonzero_b:
                    raise RuntimeError('The first optimizer step did not change the adapter.')
                print('first optimizer step passed', first_grad_norm, first_nonzero_b, flush=True)
            losses.append(loss.item())
            if len(losses) % 40 == 0:
                print('epoch', epoch + 1, 'step', len(losses), 'loss', round(losses[-1], 5), flush=True)
        history.append({'epoch': epoch + 1, 'mean_loss': sum(losses) / len(losses), 'dev': evaluate(dev)})
        print(json.dumps(history[-1]), flush=True)

    # Compare the actual forced readout, using training examples only.
    model.eval()
    with torch.inference_mode():
        enabled = logits_for(training[:BATCH])
        with model.disable_adapter():
            disabled = logits_for(training[:BATCH])
    sentinel_delta = (enabled - disabled).abs().max().item()
    if not math.isfinite(sentinel_delta) or sentinel_delta <= 1e-5:
        raise RuntimeError('The frozen adapter did not change the training sentinel logits.')
    out.mkdir(parents=True, exist_ok=True)
    adapter = out / 'adapter'
    model.save_pretrained(adapter, safe_serialization=True)
    digest = hashlib.sha256((adapter / 'adapter_model.safetensors').read_bytes()).hexdigest()
    # Open competence only after the sole trained candidate is saved and frozen.
    items = encode('competence')
    adapted = evaluate(items)
    with model.disable_adapter():
        original = evaluate(items)
    result = {'model': MODEL, 'revision': REVISION, 'rank': 8, 'adapter_sha256': digest,
              'seed': SEED, 'epochs': EPOCHS, 'batch': BATCH, 'unique_train_prompts': len(training),
              'training_history': history, 'manifest': manifest, 'adapted': adapted, 'original': original,
              'torch': str(torch.__version__), 'transformers': transformers.__version__, 'peft': peft.__version__,
              'gpu': torch.cuda.get_device_name(), 'dtype': 'float32 base / float32 adapter',
              'training_integrity': {'optimizer_steps': optimizer_steps, 'first_grad_norm': first_grad_norm,
                                     'first_nonzero_b': first_nonzero_b, 'sentinel_max_delta': sentinel_delta}}
    (out / 'competence-receipt.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--canary', action='store_true')
    args = parser.parse_args()
    receipt = run(args.data, json.loads(args.manifest.read_text()), args.out, canary=args.canary)
    print(json.dumps(receipt if args.canary else receipt['adapted'], indent=2), flush=True)
