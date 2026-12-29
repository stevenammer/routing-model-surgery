"""V11 final-token edits, with the same-condition donor as an eighth arm."""
from collections import defaultdict

from v9.atlas import CONDITIONS, LABELS, OTHER_BOTH, OTHER_RULE, STATES
from v13.score import ARMS, BLOCKS


def measure(model, layers, ids, train, test):
    import torch

    if len(layers) != len(BLOCKS):
        raise ValueError("expected 24 language blocks")
    device = next(model.parameters()).device
    gen = torch.Generator().manual_seed(110011)
    right = [LABELS.index(k) ^ STATES.index(s) for k, s in CONDITIONS]

    def margin(logits, i):
        return (logits[1 - right[i]] - logits[right[i]]).item()

    def scale(delta, norm):
        return delta * (norm / delta.flatten(1).norm(dim=1).clamp_min(1e-12))[:, None, None]

    def forward(batch, capture=None, block=None, positions=None, edit=None):
        hidden, handles = {}, []

        def add(module, args, output):
            result = output.clone()
            result[:, positions, :] += edit
            return result

        def save(b):
            def hook(module, args, output):
                hidden[b] = output[:, capture, :].detach()
            return hook

        try:
            if capture is not None:
                for b in BLOCKS:
                    handles.append(layers[b].register_forward_hook(save(b)))
            if edit is not None:
                handles.append(layers[block].register_forward_hook(add))
            with torch.inference_mode():
                output = model(input_ids=torch.tensor(batch, device=device), use_cache=False, logits_to_keep=1)
                return output.logits[:, -1, ids].float().cpu(), hidden
        finally:
            for handle in handles:
                handle.remove()

    # The stored difference uses only the original V9 map.
    kept = defaultdict(list)
    for seqs, spans in train.values():
        _, hidden = forward(seqs, spans["final"])
        for b, h in hidden.items():
            kept[b].append((h[1] - h[0] + h[3] - h[2]) / 2)
    stored = {b: torch.stack(values).mean(0) for b, values in kept.items()}
    sign = torch.tensor([1., -1., 1., -1.], device=device).reshape(-1, 1, 1)
    rows = []
    for family in sorted({f for f, p in test}):
        clean = {}
        for p in (0, 1):
            seqs, spans = test[family, p]
            clean[p] = forward(seqs, spans["rule"] + spans["final"])
        for p in (0, 1):
            seqs, spans = test[family, p]
            base, mine = clean[p]
            donor = clean[1-p][1]
            for b in BLOCKS:
                h, d = mine[b][:, -1:], donor[b][:, -1:]
                route = d[OTHER_BOTH] - d[OTHER_RULE]
                letter = d[OTHER_RULE] - d
                n = route.flatten(1).norm(dim=1)
                length = letter.flatten(1).norm(dim=1)
                unit = route.flatten(1) / n.clamp_min(1e-12)[:, None]
                rnd = torch.randn(unit.shape, generator=gen).to(route)
                rnd -= (rnd * unit).sum(1, keepdim=True) * unit
                edits = [route, letter, scale(d[OTHER_RULE] - h[OTHER_RULE], n),
                         scale(rnd.reshape_as(route), n), torch.zeros_like(route),
                         sign * stored[b], -sign * stored[b], scale(d - h, length)]
                got, _ = forward(seqs * len(edits), block=b, positions=spans["final"], edit=torch.cat(edits))
                rule = mine[b][:, :-1]
                swap, _ = forward(seqs, block=b, positions=spans["rule"], edit=rule[OTHER_RULE] - rule)
                norms = torch.stack((n, length), 1).tolist()
                for i, (key, state) in enumerate(CONDITIONS):
                    arms = {a: margin(got[j*4+i], i) for j, a in enumerate(ARMS)}
                    rows.append(dict(family=family, pair=p, mapping=key, state=state, block=b,
                                     base=margin(base[i], i), route_norm=norms[i][0], letter_norm=norms[i][1],
                                     arms=arms, swapped=margin(swap[i], i)))
        print(family, "done", flush=True)
    return rows
