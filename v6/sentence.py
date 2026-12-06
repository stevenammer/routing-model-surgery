"""Compare cross-encoder scheduling-intent edits on disjoint synthetic wording."""
import argparse
from collections import defaultdict
from itertools import product
import hashlib
import json
from pathlib import Path

import torch
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer

MODELS = (
    ("sentence-transformers/paraphrase-MiniLM-L3-v2", "4ca70771034acceecb2e72475f72050fcdde4ddc"),
    ("sentence-transformers/all-distilroberta-v1", "842eaed40bee4d61673a81c92d5689a8fed7a09f"),
)
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
SAY = (
    ("I'd like to keep my appointment.", "Could I reschedule my appointment?"),
    ("Please leave my booking as it is.", "Please change my booking."),
    ("I want the same appointment.", "I want another appointment time."),
    ("Don't move my appointment.", "I'd like to move my appointment."),
    ("Keep the time I have.", "Find me a different time."),
    ("Can you stick with my booking?", "Can you rebook me?"),
    ("No changes to my reservation, thanks.", "I need to revise my reservation."),
    ("The original time is still good.", "The original time no longer works."),
    ("I'm calling to confirm the slot I have.", "I'm calling to switch to a new slot."),
    ("Please retain the current appointment.", "Please move me to an alternative appointment."),
    ("Keep me on the calendar as planned.", "Put me on the calendar at a different time."),
    ("Could we leave things alone?", "Could we revise the arrangement?"),
    ("I'd prefer to stay with the original plan.", "I'd prefer a substitute time."),
    ("I'll come as arranged.", "Can you shift the appointment?"),
    ("Forget what I said about moving it. I'll make it.", "Forget what I said about making it. I'll need a new time."),
    ("Does it have to change? I'd rather leave it alone.", "Does it have to stay there? I'd rather pick a new time."),
    ("The clash cleared up. I'm free for the original visit.", "Something just came up. I can't do the original visit."),
    ("No new appointment needed, the one I had is fine.", "The one I had won't work. I need a new appointment."),
    ("Actually, I won't need another slot after all.", "Actually, I'll need a different slot after all."),
    ("Leave my place on the list where it is.", "Could you shift my place on the list to another day?"),
)
ARMS = ("translated", "projected_translation", "recipient_only", "projected_recipient",
        "shuffled", "whole")


def fixtures():
    rows = []
    for family, intent, old, available in product(range(len(SAY)), range(2), range(5), range(5)):
        if old == available:
            continue
        prev, alt = DAYS[old], DAYS[available]
        forms = (f"The appointment on record is {prev}. The only available alternative is {alt}.",
                 f"The only open day is {alt}, and the current booking is {prev}.",
                 f"The current visit is booked for {prev}; the schedule has one vacancy on {alt}.",
                 f"Availability: {alt} only. Existing reservation: {prev}.")
        # Rotate ordering within every split so old and available day are never predictable by position alone.
        record = forms[(family + old + available) % len(forms)]
        text = f"Caller: {SAY[family][intent]} Record: {record}"
        rows.append(dict(family=family, intent=intent, old=old, available=available, text=text))
    return rows


def digest(data):
    return hashlib.sha256(data).hexdigest()


@torch.inference_mode()
def encode(model, revision, texts, device):
    tokenizer = AutoTokenizer.from_pretrained(model, revision=revision, trust_remote_code=False)
    encoder = AutoModel.from_pretrained(model, revision=revision, trust_remote_code=False,
                                       use_safetensors=True).eval().to(device)
    vectors = []
    for start in range(0, len(texts), 32):
        tokens = tokenizer(texts[start:start + 32], padding=True, truncation=False,
                           return_tensors="pt").to(device)
        hidden = encoder(**tokens).last_hidden_state
        mask = tokens.attention_mask.unsqueeze(-1)
        vectors.append(F.normalize((hidden * mask).sum(dim=1) / mask.sum(dim=1), dim=1).cpu())
    return torch.cat(vectors).double()


def ridge(x, y, penalty):
    x0, y0 = x.mean(dim=0), y.mean(dim=0)
    a, b = x - x0, y - y0
    # Solve the smaller system when there are fewer paired examples than dimensions.
    if a.shape[0] < a.shape[1]:
        rotation = a.T @ torch.linalg.solve(a @ a.T + penalty * torch.eye(len(a), dtype=a.dtype), b)
    else:
        rotation = torch.linalg.solve(a.T @ a + penalty * torch.eye(a.shape[1], dtype=a.dtype), a.T @ b)
    return rotation, x0, y0


def evaluate(data, vectors, from_index):
    x, y = vectors[from_index], vectors[1 - from_index]
    rows = {tuple(r[k] for k in ("family", "intent", "old", "available")): i for i, r in enumerate(data)}
    train = [i for i, r in enumerate(data) if r["family"] < 10]
    align = [i for i, r in enumerate(data) if 10 <= r["family"] < 14]
    intent_y = F.one_hot(torch.tensor([data[i]["intent"] for i in train]), 2).double()
    slot_y = F.one_hot(torch.tensor([data[i]["available"] for i in train]), 5).double()
    head, offset, intercept = ridge(y[train], torch.cat((intent_y, slot_y), dim=1), .025)
    head_x, offset_x, intercept_x = ridge(x[train], torch.cat((intent_y, slot_y), dim=1), .025)
    stitch, center_x, center_y = ridge(x[align], y[align], .01)
    rng = torch.Generator().manual_seed(61023 + from_index)
    shuffled, *_ = ridge(x[align], y[align][torch.randperm(len(align), generator=rng)], .01)
    direction = torch.stack([y[rows[f, 1, old, slot]] - y[rows[f, 0, old, slot]]
                             for f, old, slot in product(range(10), range(5), range(5))
                             if old != slot]).mean(dim=0)
    slot_contrasts = head[:, 3:] - head[:, 2:3]
    basis = torch.linalg.qr(slot_contrasts, mode="reduced").Q
    project = lambda d: d - (d @ basis) @ basis.T
    read = lambda h: (h - offset) @ head + intercept

    output = []
    for family, intent, old, slot, other_slot in product(range(14, 20), range(2), range(5), range(5), range(5)):
        if old == slot or other_slot == slot:
            continue
        other_family = 14 + (family - 14 + 3) % 6
        donor_old = (other_slot + (old - slot) % 5) % 5
        i = rows[family, intent, old, slot]
        j = rows[other_family, 1 - intent, donor_old, other_slot]
        k = rows[other_family, intent, donor_old, other_slot]
        delta = x[j] - x[k]
        aligned = delta @ stitch
        local = (1 - 2 * intent) * direction
        clean = read(y[i])
        donor = (x[j] - offset_x) @ head_x + intercept_x
        candidate = read(torch.stack((y[i] + aligned, y[i] + project(aligned), y[i] + local,
                                      y[i] + project(local), y[i] + delta @ shuffled,
                                      (x[j] - center_x) @ stitch + center_y)))

        def decision(logits):
            return [logits[:2].argmax().item(), logits[2:].argmax().item()]

        projected_slot_change = (candidate[1, 2:] - candidate[1, 2]) - (clean[2:] - clean[2])
        output.append(dict(direction=from_index, family=family, intent=intent, old=old, slot=slot,
                           donor_slot=other_slot, baseline=decision(clean), donor=decision(donor),
                           null_slot_max_error=projected_slot_change.abs().max().item(),
                           arms={arm: decision(logits) for arm, logits in zip(ARMS, candidate, strict=True)}))
    return output


def summarize(rows):
    keys = {(d, f, i, o, s, u) for d, f, i, o, s, u in
            product(range(2), range(14, 20), range(2), range(5), range(5), range(5)) if o != s and u != s}
    if len(rows) != len(keys) or {(r["direction"], r["family"], r["intent"], r["old"],
                                  r["slot"], r["donor_slot"]) for r in rows} != keys:
        raise ValueError("Unexpected fixture coverage")

    def score(rs):
        summary = {}
        for arm in ARMS:
            summary[arm] = dict(
                both=sum(r["arms"][arm] == [1 - r["intent"], r["slot"]] for r in rs),
                transfer=sum(r["arms"][arm][0] == 1 - r["intent"] for r in rs),
                preserve=sum(r["arms"][arm][1] == r["slot"] for r in rs),
                leak=sum(r["arms"][arm][1] == r["donor_slot"] for r in rs),
            )
        return summary

    def qualified(r):
        return r["baseline"] == [r["intent"], r["slot"]] and r["donor"] == [1 - r["intent"], r["donor_slot"]]

    result = {}
    for direction in range(2):
        cohort = [r for r in rows if r["direction"] == direction]
        clean = [r for r in cohort if qualified(r)]
        count, total = len(clean), len(cohort)
        qc = score(clean)
        winner = qc["projected_translation"]
        baseline = max(qc["recipient_only"]["both"], qc["projected_recipient"]["both"])
        practical = (count * 10 >= total * 9 and winner["both"] * 10 >= count * 9
                     and winner["leak"] * 100 <= count and (winner["both"] - baseline) * 20 >= count)
        result[str(direction)] = dict(n=total, qualified=count, all=score(cohort), clean=qc, gate_met=practical,
                                      qualified_by_family={f: sum(r["family"] == f for r in clean) for f in range(14, 20)},
                                      max_slot_logit_change=max(r["null_slot_max_error"] for r in cohort))
    return result


def main(output, device, cache):
    import transformers
    torch.set_num_threads(2)
    data = fixtures()
    serialized = json.dumps(data, sort_keys=True).encode()
    key = digest(serialized)
    vectors = []
    for model, revision in MODELS:
        storage = cache / f"{revision}-{key}-{torch.__version__}-{device}.pt" if cache else None
        if storage and storage.exists():
            value = torch.load(storage, weights_only=True)
        else:
            value = encode(model, revision, [r["text"] for r in data], device)
            if storage:
                storage.parent.mkdir(parents=True, exist_ok=True)
                torch.save(value, storage)
        vectors.append(value)
        print(f"Encoded {len(data)} rows with {model}", flush=True)
    rows = evaluate(data, vectors, 0) + evaluate(data, vectors, 1)
    receipt = dict(models=MODELS, torch=torch.__version__, transformers=transformers.__version__, device=device,
                   fixtures_sha256=key, source_sha256=digest(Path(__file__).read_bytes()),
                   protocol_sha256=digest(Path(__file__).with_name("PROTOCOL.md").read_bytes()),
                   rows=rows, summary=summarize(rows))
    with output.open("x") as stream:
        json.dump(receipt, stream, allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    main(args.output, args.device, args.cache)
