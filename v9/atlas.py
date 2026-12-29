"""V9: map every block and span for a route that isn't yet a letter, then confirm one spot on new families."""
from collections import defaultdict
import hashlib, json, sys
from itertools import product
from pathlib import Path
from statistics import mean
from v2.fixtures import family_cases
from v4.prefix import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256, LABELS, MODEL, REVISION, ROOT, STATES, sha
from v5.joint import encode

SETS = {"map": (range(400, 408), "acorn basin cedar dapple eider fescue gorse hemlock".split()),
        "confirm": (range(500, 508), "inlet jackdaw knoll larch marten nettle osier plover".split())}
SPANS = ("facts", "post_facts", "rule", "tail", "final", "after_facts")
ARMS = ("route", "same_rule", "sham", "random", "no_op")
CONDITIONS = list(product(LABELS, STATES)); OTHER_RULE, OTHER_BOTH, OTHER_ROUTE = [2, 3, 0, 1], [3, 2, 1, 0], [1, 0, 3, 2]


def fixtures(name):
    families, domains = SETS[name]
    for i, (family, domain) in enumerate(zip(families, domains, strict=True)):
        lead = ("The work order needs {req}.", "Someone asked for a job that uses {req}.")[i // 4]
        layout = ("Shelf count\n{flags}", "Morning readings\n{flags}", "Equipment on site\n{flags}", "Latest switch values\n{flags}")[i % 4]
        for row in family_cases("atlas-v9", family, domain, lead, layout):
            if row["pair"] < 2 and row["panel"] == "same_count": yield row


def prepare(tokenizer, name):
    grouped = defaultdict(dict)
    for row in fixtures(name): grouped[row["family"], row["pair"]][row["local_key"], row["state"]] = row
    out = {}
    for group, rows in grouped.items():
        assert len(rows) == 4 and len({sum(r["flags"].values()) for r in rows.values()}) == 1
        seqs, roles = zip(*(encode(tokenizer, rows[k]) for k in CONDITIONS)); flags = roles[0]
        assert len({len(s) for s in seqs}) == 1 and all(r == flags for r in roles)
        diff = lambda i, j: [k for k, (a, b) in enumerate(zip(seqs[i], seqs[j])) if a != b]
        rule = diff(0, 2); assert len(rule) == 2 and rule == diff(1, 3) and set(diff(0, 1)) == set(diff(2, 3)) == set(flags[:2])
        last = len(seqs[0]) - 1; assert max(flags) + 1 < rule[0] < rule[1] < last - 1
        spans = {"facts": list(flags), "post_facts": list(range(max(flags) + 1, rule[0])), "rule": list(range(rule[0], rule[1] + 1)),
                 "tail": list(range(rule[1] + 1, last)), "final": [last], "after_facts": list(range(max(flags) + 1, last + 1))}
        out[group] = (list(seqs), spans)
    for f in SETS[name][0]: assert all(len(out[f, 0][1][s]) == len(out[f, 1][1][s]) for s in SPANS), "spans don't line up"
    return out


def edge(r): return r["arms"]["route"] - max(r["base"], r["arms"]["sham"], r["arms"]["random"])
def flips(rows, arm): return sum(r["base"] < 0 < r["arms"][arm] for r in rows)


def pick(rows):
    spots = defaultdict(list)
    for r in rows: spots[r["block"], r["span"]].append(edge(r))
    return max(((b, s) for b, s in spots if s != "facts"), key=lambda k: (mean(spots[k]), -k[0], -SPANS.index(k[1])))


def gate(rows):
    fams = sorted({r["family"] for r in rows}); clean = {s: sum(r["base"] < 0 for r in rows if r["state"] == s) for s in STATES}
    out = dict(n=len(rows), clean=clean, no_op_error=max(abs(r["base"] - r["arms"]["no_op"]) for r in rows), flips={a: flips(rows, a) for a in ARMS}, mean_edge=mean(map(edge, rows)),
               by_rule={k: mean(edge(r) for r in rows if r["mapping"] == k) for k in LABELS}, positive_families=sum(mean(edge(r) for r in rows if r["family"] == f) > 0 for f in fams))
    out["passed"] = bool(len(rows) == 64 and min(clean.values()) >= 29 and out["no_op_error"] <= .0002 and out["flips"]["route"] >= 16 and out["mean_edge"] >= .5 and min(out["by_rule"].values()) > 0 and out["positive_families"] >= 6)
    return out


def main(output, source=None, device="cuda", check=False, limit=None):
    import torch, transformers
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    opts = {"local_files_only": True} if source else {"revision": REVISION}; src = source or MODEL
    tok = AutoTokenizer.from_pretrained(src, trust_remote_code=False, **opts); ids = [tok.encode(" " + l, add_special_tokens=False)[0] for l in LABELS]
    data = {n: prepare(tok, n) for n in SETS}; print({n: len(d) for n, d in data.items()}, "prompt sets line up", flush=True)
    if check: return data
    torch.backends.cuda.matmul.allow_tf32 = False; adapter = ROOT / "results/v2/qualification/adapter"
    for f, d in (("adapter_config.json", ADAPTER_CONFIG_SHA256), ("adapter_model.safetensors", ADAPTER_SHA256)): assert sha((adapter / f).read_bytes()) == d, "adapter changed"
    from peft import PeftModel
    base = Qwen3_5ForConditionalGeneration.from_pretrained(src, dtype=torch.float32, use_safetensors=True, **opts).eval().to(device)
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval(); layers = base.model.language_model.layers; B = range(len(layers)); gen = torch.Generator().manual_seed(90009)

    def forward(batch, capture=False, block=None, positions=None, edit=None):
        hidden, handles = {}, []
        if capture: handles = [layers[b].register_forward_hook(lambda m, a, o, b=b: hidden.__setitem__(b, o.detach().clone())) for b in B]
        if edit is not None:
            def add(m, a, o): o = o.clone(); o[:, positions, :] += edit; return o
            handles.append(layers[block].register_forward_hook(add))
        try:
            with torch.inference_mode(): return model(input_ids=torch.tensor(batch, device=device), use_cache=False, logits_to_keep=1).logits[:, -1, ids].float().cpu(), hidden
        finally: [h.remove() for h in handles]

    right = [LABELS.index(k) ^ STATES.index(s) for k, s in CONDITIONS]; margin = lambda v, i: (v[1 - right[i]] - v[right[i]]).item()
    scale = lambda d, n: d * (n / d.flatten(1).norm(dim=1).clamp_min(1e-12)).reshape(-1, 1, 1)

    def measure(name, spots, stored=None, keep=None):
        rows = []
        for f in SETS[name][0]:
            clean = {p: forward(data[name][f, p][0], capture=True) for p in range(2)}
            for p in range(2):
                seqs, spans = data[name][f, p]; mine, theirs, others = clean[p][1], clean[1 - p][1], data[name][f, 1 - p][1]
                for b, s in spots:
                    h, d = mine[b][:, spans[s]], theirs[b][:, others[s]]; route = d[OTHER_BOTH] - d[OTHER_RULE]; n = route.flatten(1).norm(dim=1)
                    unit = route.flatten(1) / n.clamp_min(1e-12)[:, None]; rnd = torch.randn(unit.shape, generator=gen).to(route); rnd -= (rnd * unit).sum(1, keepdim=True) * unit
                    edits = [route, d[OTHER_ROUTE] - d, scale(d[OTHER_RULE] - h[OTHER_RULE], n), scale(rnd.reshape_as(route), n), torch.zeros_like(route)]
                    if keep is not None: keep.append((f, p, route.cpu()))
                    if stored is not None and stored.shape[0] == route.shape[1]:
                        sign = torch.tensor([1., -1., 1., -1.], device=device).reshape(-1, 1, 1); edits += [sign * stored.to(route), -sign * stored.to(route)]
                    got, _ = forward(seqs * len(edits), block=b, positions=spans[s], edit=torch.cat(edits))
                    for i, (key, state) in enumerate(CONDITIONS):
                        v = [margin(got[a * 4 + i], i) for a in range(len(edits))]
                        rows.append(dict(set=name, family=f, pair=p, mapping=key, state=state, block=b, span=s, base=margin(clean[p][0][i], i), arms=dict(zip(ARMS, v)), stored=v[5:] or None))
            print(name, f, "done", flush=True)
        return rows

    atlas = measure("map", [(b, s) for b in B for s in SPANS]); b, s = pick(atlas); print("picked", b, s, flush=True)
    keep = []; measure("map", [(b, s)], keep=keep); sizes = {k[2].shape[1] for k in keep}; stored = None
    if len(sizes) == 1: stored = torch.stack([(r[0] - r[1] + r[2] - r[3]) / 4 for _, _, r in keep]).mean(0)
    confirm = measure("confirm", [(b, s)], stored=stored); g = gate(confirm); out = dict(picked=[b, s], spots=len(B) * len(SPANS), gate=g)
    got = [r for r in confirm if r["stored"]]
    if got: out["stored_vector"] = dict(n=len(got), right_way=sum(r["base"] < 0 < r["stored"][0] for r in got), wrong_way=sum(r["base"] < 0 < r["stored"][1] for r in got), counts=g["passed"])
    print(json.dumps(out, indent=1), flush=True)
    json.dump(dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256, source_sha256=sha(Path(__file__).read_bytes()), torch=torch.__version__, transformers=transformers.__version__, device=torch.cuda.get_device_name(0) if device == "cuda" else "CPU",
                   summary=out, atlas=atlas, confirm=confirm), open(output, "w"))


if __name__ == "__main__": main(sys.argv[1])
