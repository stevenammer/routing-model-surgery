"""V11: does the final token alone hold the decision at block 14 and the letter at block 15?"""
from collections import defaultdict
import json, sys
from pathlib import Path
from statistics import mean
from v2.fixtures import family_cases
from v4.prefix import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256, LABELS, MODEL, REVISION, ROOT, STATES, sha
from v5.joint import encode
from v9 import atlas
from v9.atlas import CONDITIONS, OTHER_BOTH, OTHER_ROUTE, OTHER_RULE

FRESH = (range(600, 608), "auger bobbin caliper dowel ferrule gimlet hasp ingot".split()); BLOCKS = range(12, 18); KEY, NEXT = 14, 15
ARMS = ("route", "letter", "sham", "random", "no_op", "stored_right", "stored_wrong")


def fresh(panels):
    for i, (family, domain) in enumerate(zip(*FRESH, strict=True)):
        lead = ("Before we start this one, confirm {req}.", "The customer's job can't run without {req}.")[i // 4]
        layout = ("What the bench reports\n{flags}", "Tonight's checklist\n{flags}", "Gear in the van\n{flags}", "Sensor page\n{flags}")[i % 4]
        for row in family_cases("single-v11", family, domain, lead, layout):
            if row["pair"] < 2 and row["panel"] in panels: yield row


def verdicts(rows, tol=.0002):
    out = {"blocks": {}}
    for b in sorted({r["block"] for r in rows}):
        R = [r for r in rows if r["block"] == b]; g = atlas.gate([dict(r, arms=dict(r["arms"], same_rule=r["arms"]["route"])) for r in R]); g["flips"] = {a: atlas.flips(R, a) for a in ARMS}; out["blocks"][b] = g
    k, n = out["blocks"][KEY], out["blocks"][NEXT]
    out["q1_decision_at_14"] = bool(k["passed"] and k["flips"]["letter"] < 4); out["q2_letter_at_15"] = bool(n["flips"]["letter"] >= 48 and n["flips"]["route"] < 4)
    out["q3_stored_vector"] = bool(k["flips"]["stored_right"] >= 48 and k["flips"]["stored_wrong"] < 4); return out


def main(output, source=None, device="cuda", check=False, smoke=False):
    import torch, transformers
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    opts = {"local_files_only": True} if source else {"revision": REVISION}; src = source or MODEL
    tok = AutoTokenizer.from_pretrained(src, trust_remote_code=False, **opts); ids = [tok.encode(" " + l, add_special_tokens=False)[0] for l in LABELS]
    train = atlas.prepare(tok, "map"); old = atlas.fixtures
    if smoke: test, fams, panels = train, [400], None  # practice only: families V9 already used
    else:
        atlas.SETS["fresh"] = FRESH; atlas.fixtures = lambda name: fresh(("same_count",)); test, fams = atlas.prepare(tok, "fresh"), list(FRESH[0]); atlas.fixtures = old
    others = [] if smoke else list(fresh(("main", "irrelevant"))); print(len(train), len(test), len(others), "prompts line up", flush=True)
    if check: return test, others, tok
    torch.backends.cuda.matmul.allow_tf32 = False; adapter = ROOT / "results/v2/qualification/adapter"
    for f, d in (("adapter_config.json", ADAPTER_CONFIG_SHA256), ("adapter_model.safetensors", ADAPTER_SHA256)): assert sha((adapter / f).read_bytes()) == d, "adapter changed"
    from peft import PeftModel
    base = Qwen3_5ForConditionalGeneration.from_pretrained(src, dtype=torch.float32, use_safetensors=True, **opts).eval().to(device)
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval(); layers = base.model.language_model.layers; gen = torch.Generator().manual_seed(110011)

    def forward(batch, capture=False, block=None, positions=None, edit=None):
        hidden, handles = {}, []
        if capture: handles = [layers[b].register_forward_hook(lambda m, a, o, b=b: hidden.__setitem__(b, o.detach().clone())) for b in BLOCKS]
        if edit is not None:
            def add(m, a, o): o = o.clone(); o[:, positions, :] += edit; return o
            handles.append(layers[block].register_forward_hook(add))
        try:
            with torch.inference_mode(): return model(input_ids=torch.tensor(batch, device=device), use_cache=False, logits_to_keep=1).logits[:, -1, ids].float().cpu(), hidden
        finally: [h.remove() for h in handles]

    right = [LABELS.index(k) ^ STATES.index(s) for k, s in CONDITIONS]; margin = lambda v, i: (v[1 - right[i]] - v[right[i]]).item()
    scale = lambda d, n: d * (n / d.flatten(1).norm(dim=1).clamp_min(1e-12)).reshape(-1, 1, 1)
    kept = defaultdict(list)  # stored vectors come from V9's map families only
    for (f, p), (seqs, spans) in train.items():
        if smoke and f > 401: continue
        h = forward(seqs, capture=True)[1]
        for b in BLOCKS: kept[b].append((h[b][1, -1:] - h[b][0, -1:] + h[b][3, -1:] - h[b][2, -1:]) / 2)
    stored = {b: torch.stack(v).mean(0) for b, v in kept.items()}; sign = torch.tensor([1., -1., 1., -1.], device=device).reshape(-1, 1, 1); rows, rule, extra = [], [], []
    for f in fams:
        clean = {p: forward(test[f, p][0], capture=True) for p in range(2)}
        for p in range(2):
            seqs, spans = test[f, p]; last = spans["final"]
            for b in BLOCKS:
                h, d = clean[p][1][b][:, last], clean[1 - p][1][b][:, last]; route = d[OTHER_BOTH] - d[OTHER_RULE]; n = route.flatten(1).norm(dim=1)
                unit = route.flatten(1) / n.clamp_min(1e-12)[:, None]; rnd = torch.randn(unit.shape, generator=gen).to(route); rnd -= (rnd * unit).sum(1, keepdim=True) * unit
                edits = [route, d[OTHER_RULE] - d, scale(d[OTHER_RULE] - h[OTHER_RULE], n), scale(rnd.reshape_as(route), n), torch.zeros_like(route), sign * stored[b], -sign * stored[b]]
                got, _ = forward(seqs * len(edits), block=b, positions=last, edit=torch.cat(edits))
                r = clean[p][1][b][:, spans["rule"]]; swapped, _ = forward(seqs, block=b, positions=spans["rule"], edit=r[OTHER_RULE] - r)
                for i, (key, state) in enumerate(CONDITIONS):
                    who = dict(family=f, pair=p, mapping=key, state=state, block=b, base=margin(clean[p][0][i], i))
                    rows.append(dict(who, arms={a: margin(got[j * 4 + i], i) for j, a in enumerate(ARMS)})); rule.append(dict(who, swapped=margin(swapped[i], i)))
        print(f, "done", flush=True)
    for row in others:
        s = encode(tok, row)[0]; i = CONDITIONS.index((row["local_key"], row["state"])); e = sign[i:i + 1] * stored[KEY]
        extra.append(dict(panel=row["panel"], family=row["family"], state=row["state"], base=margin(forward([s])[0][0], i), stored_right=margin(forward([s], block=KEY, positions=[len(s) - 1], edit=e)[0][0], i), stored_wrong=margin(forward([s], block=KEY, positions=[len(s) - 1], edit=-e)[0][0], i)))
    out = {"rows": len(rows)} if smoke else verdicts(rows)
    if smoke: out["flips"] = {b: {a: atlas.flips([r for r in rows if r["block"] == b], a) for a in ARMS} for b in BLOCKS}
    out["rule_swap_flips"] = {b: sum(r["base"] < 0 < r["swapped"] for r in rule if r["block"] == b) for b in BLOCKS}
    out["other_prompts"] = {q: dict(n=len(R), right=sum(r["base"] < 0 for r in R), stored_right=sum(r["base"] < 0 < r["stored_right"] for r in R), stored_wrong=sum(r["base"] < 0 < r["stored_wrong"] for r in R)) for q in ("main", "irrelevant") for R in [[r for r in extra if r["panel"] == q]] if R}
    print(json.dumps(out, indent=1), flush=True)
    json.dump(dict(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256, source_sha256=sha(Path(__file__).read_bytes()), torch=torch.__version__, transformers=transformers.__version__, device=torch.cuda.get_device_name(0) if device == "cuda" else "CPU", summary=out, rows=rows, rule_swap=rule, other_prompts=extra), open(output, "w"))


if __name__ == "__main__": main(sys.argv[1])
