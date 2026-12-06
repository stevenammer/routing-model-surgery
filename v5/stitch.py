"""Train small synthetic schedulers and transplant intent across learned representations."""
import argparse
from itertools import product
import json
from pathlib import Path

import torch
from torch import nn
from torch.nn import functional as F

SLOTS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
INTENTS = ("keep", "reschedule")
SEEDS = (271, 509, 743)
REPLICATION_SEEDS = (811, 927, 1049)
ARMS = ("translated_delta", "raw_delta", "shuffled_delta", "same_intent_delta", "translated_whole")


class Scheduler(nn.Module):
    def __init__(self, wide):
        super().__init__()
        self.encoder = (nn.Sequential(nn.Linear(8, 32), nn.Tanh(), nn.Linear(32, 12))
                        if wide else nn.Sequential(nn.Linear(8, 24), nn.GELU(), nn.Linear(24, 12)))
        self.readout = nn.Sequential(nn.Linear(14, 32), nn.Tanh(), nn.Linear(32, 8))

    def decode(self, state, mapping):
        return self.readout(torch.cat((state, F.one_hot(mapping, 2)), dim=1))


def inputs(intent, slot, rng, noise):
    signal = torch.cat((F.one_hot(intent, 2), F.one_hot(slot, 6)), dim=1)
    return signal + noise * torch.randn(signal.shape, generator=rng)


def train(seed, wide, steps):
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed)
    model = Scheduler(wide)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.01)
    for _ in range(steps):
        intent = torch.randint(2, (128,), generator=rng)
        slot = torch.randint(6, (128,), generator=rng)
        mapping = torch.randint(2, (128,), generator=rng)
        logits = model.decode(model.encoder(inputs(intent, slot, rng, .17)), mapping)
        loss = F.cross_entropy(logits[:, :2], intent ^ mapping) + F.cross_entropy(logits[:, 2:], slot)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
    return model.eval()


def fit(x, y):
    x_mean, y_mean = x.mean(0), y.mean(0)
    x, y = x - x_mean, y - y_mean
    matrix = torch.linalg.solve(x.T @ x + .1 * torch.eye(x.shape[1]), x.T @ y)
    return matrix, x_mean, y_mean


@torch.no_grad()
def evaluate(seed, source, target):
    rng = torch.Generator().manual_seed(seed + 10000)
    intents = torch.randint(2, (480,), generator=rng)
    slots = torch.randint(6, (480,), generator=rng)
    calibration = inputs(intents, slots, rng, .16)
    x, y = source.encoder(calibration), target.encoder(calibration)
    matrix, x_mean, y_mean = fit(x, y)
    shuffled, _, _ = fit(x, y[torch.randperm(len(y), generator=rng)])

    fixture = [(intent, slot, donor, mapping) for intent, slot, donor, mapping
               in product(range(2), range(6), range(6), range(2)) if slot != donor]
    intent, recipient_slot, donor_slot, mapping = torch.tensor(fixture).T
    other = intent ^ 1
    recipient_features = inputs(intent, recipient_slot, rng, .11)
    donor_features = inputs(other, donor_slot, rng, .11)
    donor_same_intent = donor_features.clone()
    donor_same_intent[:, :2] += (F.one_hot(intent, 2) - F.one_hot(other, 2))
    donor_same_slot = (donor_slot + 1) % len(SLOTS)
    donor_sham = donor_same_intent.clone()
    donor_sham[:, 2:] += (F.one_hot(donor_same_slot, 6) - F.one_hot(donor_slot, 6))
    recipient = target.encoder(recipient_features)
    donor = source.encoder(donor_features)
    source_reference = source.encoder(donor_same_intent)
    delta = donor - source_reference
    translated = delta @ matrix
    baseline = target.decode(recipient, mapping)
    clean_donor = source.decode(donor, mapping ^ 1)
    rows = []
    interventions = (
        recipient + translated, recipient + delta, recipient + delta @ shuffled,
        recipient + (source.encoder(donor_sham) - source_reference) @ matrix,
        (donor - x_mean) @ matrix + y_mean,
    )
    def decoded(logits):
        return (logits[:, :2].argmax(dim=1) ^ mapping).tolist(), logits[:, 2:].argmax(dim=1).tolist()

    projected = [decoded(target.decode(item, mapping)) for item in interventions]
    base_intent, base_slot = decoded(baseline)
    donor_intent = (clean_donor[:, :2].argmax(dim=1) ^ mapping ^ 1).tolist()
    donor_result_slot = clean_donor[:, 2:].argmax(dim=1).tolist()
    for index, (original, requested, held_by_donor, key) in enumerate(fixture):
        rows.append(dict(seed=seed, original=original, recipient_slot=requested, donor_slot=held_by_donor,
                         mapping=key, clean=[base_intent[index], base_slot[index]],
                         donor=[donor_intent[index], donor_result_slot[index]],
                         arms={arm: [pred_intent[index], pred_slot[index]]
                               for arm, (pred_intent, pred_slot) in zip(ARMS, projected, strict=True)}))
    return rows


def summarize(rows, seeds=SEEDS):
    expected = {(seed, intent, slot, donor, key) for seed, intent, slot, donor, key
                in product(seeds, range(2), range(6), range(6), range(2)) if slot != donor}
    if len(rows) != len(expected) or {(r["seed"], r["original"], r["recipient_slot"], r["donor_slot"],
                                      r["mapping"]) for r in rows} != expected:
        raise ValueError("Incomplete test fixture")
    clean = sum(r["clean"] == [r["original"], r["recipient_slot"]]
                and r["donor"] == [r["original"] ^ 1, r["donor_slot"]] for r in rows)
    result = dict(n=len(rows), both_clean=clean, arms={})
    for arm in ARMS:
        route = sum(r["arms"][arm][0] == r["original"] ^ 1 for r in rows)
        preserve = sum(r["arms"][arm][1] == r["recipient_slot"] for r in rows)
        joint = sum(r["arms"][arm] == [r["original"] ^ 1, r["recipient_slot"]] for r in rows)
        leak = sum(r["arms"][arm][1] == r["donor_slot"] for r in rows)
        result["arms"][arm] = dict(intent_transferred=route, recipient_slot_preserved=preserve,
                                   both=joint, donor_slot_leaked=leak)
    return result


def run(output, replication=False):
    torch.set_num_threads(2)
    rows = []
    seeds, steps = (REPLICATION_SEEDS, 1400) if replication else (SEEDS, 350)
    for seed in seeds:
        rows.extend(evaluate(seed, train(seed, False, steps), train(seed + 1, True, steps)))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as file:
        json.dump(dict(torch=torch.__version__, rows=rows, summary=summarize(rows, seeds)), file, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument('--replication', action='store_true')
    args = parser.parse_args()
    run(args.output, args.replication)
