"""V14 removal test. Written Dec 30, 2026, NOT RUN on the real model.
  python v14.py selftest            numpy tiny random model, no torch, no downloads
  python v14.py torchtest           tiny random torch blocks, checks the hook code on CPU
  python v14.py run REPO out.json   the real run (GPU), REPO = routing-model-surgery checkout
"""
import json, sys
import numpy as np

KEY = 14; BLOCKS = tuple(range(12, 24))
ALPHAS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0)
EDITS = ("add", "remove", "replace", "probe", "random")
OTHER_ROUTE = [1, 0, 3, 2]          # same answer rule, opposite decision
RIGHT = [0, 1, 1, 0]                # index of the right letter for (A,local),(A,escalate),(B,local),(B,escalate)
SIGN = np.array([1., -1., 1., -1.])  # +1 pushes a local prompt toward escalate
UNDECIDED = 0.4                     # a real coin flip: at most about 60 to 40 between the two letters (Instinct's fix)

# ---------- edit math (all numpy, all tested below) ----------
def unit(v): return v / max(np.linalg.norm(v), 1e-12)

def fit_probe(X, y, l2=1.0, steps=500, lr=0.1):
    Z = X - X.mean(0); s = np.abs(Z).max() or 1.0; Z = Z / s; w = np.zeros(X.shape[1]); b = 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(Z @ w + b, -30, 30)))
        w -= lr * (Z.T @ (p - y) / len(y) + l2 * w / len(y)); b -= lr * (p - y).mean()
    return unit(w)

def directions(H):
    """H: (groups, 4, d) last-token states at block KEY from the map families only."""
    stored = ((H[:, 1] - H[:, 0]) + (H[:, 3] - H[:, 2])).mean(0) / 2
    X = H.reshape(-1, H.shape[-1]); y = np.tile([0., 1., 0., 1.], len(H))
    probe = fit_probe(X, y); probe = probe if probe @ stored > 0 else -probe
    return dict(stored=stored, u=unit(stored), mu=X.mean(0), probe=probe,
                mean_local=H[:, [0, 2]].reshape(-1, X.shape[1]).mean(0),
                mean_escalate=H[:, [1, 3]].reshape(-1, X.shape[1]).mean(0))

def delta(name, alpha, h, donor, sign, D, rnd):
    """Change to add to each row of h (n, d)."""
    u = D["u"]
    if name == "add": return alpha * sign[:, None] * D["stored"]
    if name == "probe": return alpha * sign[:, None] * np.linalg.norm(D["stored"]) * D["probe"]
    if name == "remove": return -alpha * ((h - D["mu"]) @ u)[:, None] * u
    if name == "replace": return alpha * ((donor - h) @ u)[:, None] * u
    if name == "random":  # random direction at right angles to u, same size as the removal
        r = rnd - (rnd @ u)[:, None] * u
        r /= np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-12)
        return alpha * np.abs((h - D["mu"]) @ u)[:, None] * r
    raise ValueError(name)

# ---------- measurement ----------
def margin(p, ids, right):
    """logit(other letter) - logit(right letter); positive means flipped."""
    a = np.log(p[np.arange(len(p)), np.array(ids)[right]] + 1e-30)
    b = np.log(p[np.arange(len(p)), np.array(ids)[1 - np.array(right)]] + 1e-30)
    return b - a

def classify(m, p, ids, tau):
    if p[ids[0]] + p[ids[1]] < 0.5: return "broken"
    if abs(m) <= tau: return "undecided"
    return "flipped" if m > 0 else "kept"

def kl(p, q): return float(np.mean(np.sum(p * (np.log(p + 1e-30) - np.log(q + 1e-30)), axis=1)))

def experiment(model, map_groups, fresh_pairs, neutral, seed=14):
    """map_groups: list of 4 prompts. fresh_pairs: list of (4 prompts, 4 donor prompts).
    model.run(prompts, block=None, change=None) -> (probs (n,V), {block: last-token states (n,d)})
    model.lens(states) -> probs; model.ids = token ids of the two letters."""
    rng = np.random.default_rng(seed); ids = model.ids
    D = directions(np.stack([model.run(g)[1][KEY] for g in map_groups]))
    n4 = len(neutral) // 4 * 4; neutral = neutral[:n4]
    base_n, hid_n = model.run(neutral); hn = hid_n[KEY]; sign_n = np.tile(SIGN, n4 // 4)
    donor_n = np.where(sign_n[:, None] > 0, D["mean_escalate"], D["mean_local"])
    rnd_n = rng.standard_normal(hn.shape)
    side = {e: {a: kl(base_n, model.run(neutral, KEY, delta(e, a, hn, donor_n, sign_n, D, rnd_n))[0]) for a in ALPHAS} for e in EDITS}
    target = side["add"][1.0]
    matched = {e: min(ALPHAS, key=lambda a: abs(np.log(side[e][a] + 1e-12) - np.log(target + 1e-12))) for e in EDITS}
    clean = [(model.run(g), model.run(d)) for g, d in fresh_pairs]
    cm = np.concatenate([margin(c[0][0], ids, RIGHT) for c in clean]); tau = UNDECIDED; clean_size = float(np.median(np.abs(cm)))
    rows = []
    for gi, ((group, _), ((p0, hid), (_, hid_d))) in enumerate(zip(fresh_pairs, clean)):
        h = hid[KEY]; donor = hid_d[KEY][OTHER_ROUTE]; rnd = rng.standard_normal(h.shape)
        arms = [("noop", 0.0)] + [(e, a) for e in EDITS for a in sorted({1.0, matched[e], *(ALPHAS if e == "add" else ())})] + [("reverse", 1.0)]
        for e, a in arms:
            change = np.zeros_like(h) if e == "noop" else (-delta("add", a, h, donor, SIGN, D, rnd) if e == "reverse" else delta(e, a, h, donor, SIGN, D, rnd))
            p, after = model.run(group, KEY, change)
            trail = {b: margin(model.lens(after[b]), ids, RIGHT) for b in BLOCKS if b >= KEY + 1}
            proj = {b: ((after[b] - hid[b]) ** 2).sum(1) ** 0.5 for b in BLOCKS if b >= KEY}
            m = margin(p, ids, RIGHT)
            for i in range(4):
                rows.append(dict(group=gi, cond=i, edit=e, alpha=a, margin=float(m[i]), clean=float(margin(p0, ids, RIGHT)[i]),
                                 what=classify(m[i], p[i], ids, tau),
                                 lens={b: float(trail[b][i]) for b in trail}, moved={b: float(proj[b][i]) for b in proj}))
    return dict(tau=tau, clean_size=clean_size, target_kl=target, side=side, matched=matched,
                matched_ok={e: bool(0.8 <= (side[e][matched[e]] + 1e-12) / (target + 1e-12) <= 1.25) for e in EDITS}, rows=rows)

def verdict(out):
    """Does the answer still depend on the decision? effect = share right when the truth is local + share right when it is escalate - 1.
    1 means the decision still sets the answer. 0 means it doesn't, whether the model is lost or falls back to one answer."""
    rows = out["rows"]; n = sum(r["edit"] == "noop" for r in rows); k = n / 64  # limits are written for 64 prompts
    size = out["clean_size"]
    def look(e, a=1.0):
        R = [r for r in rows if r["edit"] == e and r["alpha"] == a]
        right = {t: [r["margin"] < 0 for r in R if (r["cond"] in (1, 3)) == t] for t in (False, True)}
        return dict(right_local=sum(right[False]), right_escalate=sum(right[True]), of=len(R), effect=round(sum(np.mean(v) for v in right.values()) - 1, 3),
                    median_size=round(float(np.median([abs(r["margin"]) for r in R])) / size, 3), flipped=sum(r["what"] == "flipped" for r in R),
                    undecided=sum(r["what"] == "undecided" for r in R), broken=sum(r["what"] == "broken" for r in R))
    c = dict(clean=look("noop", 0.0), add=look("add"), add_wrong_way=look("reverse"), remove=look("remove"), replace=look("replace"), probe=look("probe"), random=look("random"))
    clean_right = c["clean"]["right_local"] + c["clean"]["right_escalate"]
    gate = clean_right >= 58 * k and c["add"]["flipped"] >= 48 * k and c["add_wrong_way"]["flipped"] < 4 * k and c["random"]["flipped"] + c["random"]["undecided"] <= 4 * k and c["remove"]["broken"] <= 8 * k
    x = c["remove"]
    if not gate: v = "no verdict: the gate failed"
    elif x["effect"] <= 0.25: v = "needed: without it the answer stops depending on the decision"
    elif x["effect"] >= 0.875 and x["median_size"] >= 0.5: v = "not needed: the answer still follows the decision"
    elif x["effect"] >= 0.875: v = "weakened, still right: other directions carry it too"
    else: v = "partly: can't tell"
    return dict(counts=c, gate=bool(gate), remove=v, replace_note="replace is mostly add again, so it decides nothing", clean_right=clean_right)

# ---------- stand-in models ----------
class Tiny:
    """Random numpy 'model': 24 residual blocks. Only for checking shapes and controls."""
    def __init__(self, d=16, V=20, seed=0, planted=False):
        r = np.random.default_rng(seed); self.E = r.standard_normal((V, d)) * .5; self.W = [r.standard_normal((d, d)) * .08 for _ in range(24)]
        self.H = r.standard_normal((d, V)) * .5; self.ids = [1, 2]
    def run(self, prompts, block=None, change=None):
        x = np.stack([self.E[p].mean(0) + self.E[p[-2]] for p in prompts]); hid = {}
        for b in range(24):
            x = x + np.tanh(x @ self.W[b])
            if b == block: x = x + change
            if b in BLOCKS: hid[b] = x.copy()
        return self.lens(x), hid
    def lens(self, x):
        z = x @ self.H; z -= z.max(1, keepdims=True); p = np.exp(z); return p / p.sum(1, keepdims=True)

def selftest():
    r = np.random.default_rng(1); H = r.standard_normal((6, 4, 16)); D = directions(H); h = r.standard_normal((4, 16)); d = r.standard_normal((4, 16)); rnd = r.standard_normal((4, 16))
    u = D["u"]; f = lambda e, a=1.0: delta(e, a, h, d, SIGN, D, rnd)
    assert np.allclose((h + f("remove") - D["mu"]) @ u, 0)                       # projection gone
    assert np.allclose((h + f("replace")) @ u, d @ u)                            # projection equals donor
    for e in ("remove", "replace"): assert np.allclose(f(e) - (f(e) @ u)[:, None] * u, 0)  # nothing else moves
    assert np.allclose(f("random") @ u, 0) and np.allclose(np.linalg.norm(f("random"), axis=1), np.linalg.norm(f("remove"), axis=1))
    for e in EDITS: assert np.allclose(f(e, 0.0), 0) and f(e).shape == h.shape
    m = Tiny(); P = lambda: [list(r.integers(3, 20, 7)) for _ in range(4)]
    out = experiment(m, [P() for _ in range(8)], [(P(), P()) for _ in range(16)], [p for _ in range(10) for p in P()])
    noop = [x for x in out["rows"] if x["edit"] == "noop"]
    assert len(noop) == 64 and all(abs(x["margin"] - x["clean"]) < 1e-9 for x in noop)
    assert all(abs(x["lens"][23] - x["margin"]) < 1e-9 for x in out["rows"])     # lens at last block = real output
    v = verdict(out); assert v["counts"]["clean"]["of"] == 64 and not v["gate"] and v["remove"].startswith("no verdict")  # random model must not pass
    # the verdict rule itself, on made-up margins. Clean is -8 for everybody.
    def fake(remove, gate=True):
        rows = []
        for i in range(64):
            c = i % 4; add = 8. if gate else -8.
            for e, a, m in (("noop", 0.0, -8.), ("add", 1.0, add), ("reverse", 1.0, -12.), ("remove", 1.0, remove(i, c in (1, 3))), ("replace", 1.0, 8.), ("probe", 1.0, 8.), ("random", 1.0, -8.)):
                rows.append(dict(edit=e, alpha=a, cond=c, margin=m, clean=-8., what="undecided" if abs(m) <= UNDECIDED else "flipped" if m > 0 else "kept"))
        return verdict(dict(rows=rows, clean_size=8.))["remove"]
    assert fake(lambda i, t: -1.9).startswith("weakened") and fake(lambda i, t: -1.0).startswith("weakened")      # Instinct's false yes: all 64 still right
    assert fake(lambda i, t: -7.).startswith("not needed")
    assert fake(lambda i, t: 6. if t else -6.).startswith("needed")                                               # falls back to one answer
    assert fake(lambda i, t: .1 if (i // 4) % 2 else -.1).startswith("needed")                                    # coin flips
    assert fake(lambda i, t: 5. if i < 16 else -5.).startswith("partly") and fake(lambda i, t: .1, False).startswith("no verdict")
    print("selftest passed; matched sizes", out["matched"], "matched ok", out["matched_ok"])

# ---------- torch: hooks ----------
class Hooked:
    def __init__(self, call, layers, norm, head, ids, device):
        self.call, self.layers, self.norm, self.head, self.ids, self.device = call, layers, norm, head, ids, device
    def run(self, prompts, block=None, change=None):
        import torch
        probs, hid = [], {b: [] for b in BLOCKS}
        for i, p in enumerate(prompts):  # one prompt at a time: no padding questions
            hs, handles = [], []
            def edit(mod, args, out, i=i):
                first = out[0] if isinstance(out, tuple) else out; first = first.clone()
                first[:, -1] += torch.tensor(change[i], dtype=first.dtype, device=first.device)
                return (first, *out[1:]) if isinstance(out, tuple) else first
            if change is not None: handles.append(self.layers[block].register_forward_hook(edit))
            for b in BLOCKS:
                handles.append(self.layers[b].register_forward_hook(lambda m, a, o, b=b: hid[b].append((o[0] if isinstance(o, tuple) else o)[0, -1].detach().float().cpu().numpy())))
            try:
                with torch.inference_mode(): z = self.call(torch.tensor([p], device=self.device))
                probs.append(torch.softmax(z.float(), -1)[0].cpu().numpy())
            finally:
                for x in handles: x.remove()
        return np.stack(probs).astype(np.float64), {b: np.stack(v).astype(np.float64) for b, v in hid.items()}
    def lens(self, x):
        import torch
        w = next(self.head.parameters())
        with torch.inference_mode():
            z = self.head(self.norm(torch.tensor(x, dtype=w.dtype, device=w.device)))
            return torch.softmax(z.float(), -1).cpu().numpy().astype(np.float64)

def torchtest():
    import torch
    torch.manual_seed(0)
    class Block(torch.nn.Module):
        def __init__(s): super().__init__(); s.l = torch.nn.Linear(16, 16)
        def forward(s, x): return (x + torch.tanh(s.l(x)),)
    emb, layers, norm, head = torch.nn.Embedding(20, 16), torch.nn.ModuleList(Block() for _ in range(24)), torch.nn.LayerNorm(16), torch.nn.Linear(16, 20, bias=False)
    def call(ids):
        x = emb(ids)
        for l in layers: x = l(x)[0]
        return head(norm(x[:, -1]))
    m = Hooked(call, layers, norm, head, [1, 2], "cpu")
    prompts = [[3, 4, 5], [6, 7, 8], [9, 4, 3], [5, 5, 5]]
    p0, h0 = m.run(prompts); p1, h1 = m.run(prompts, KEY, np.zeros((4, 16))); p2, h2 = m.run(prompts, KEY, np.ones((4, 16)))
    assert np.allclose(p0, p1) and np.allclose(h2[KEY] - h0[KEY], 1, atol=1e-5) and np.allclose(h2[13], h0[13]) and not np.allclose(p0, p2)
    assert np.allclose(m.lens(h0[23]), p0, atol=1e-5); print("torchtest passed")

# ---------- the real run ----------
FRESH = (range(700, 708), "awl bradawl chisel gouge mallet rasp spokeshave trowel".split())

def run(repo, output):
    import torch
    sys.path.insert(0, repo)
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    from peft import PeftModel
    from v2.fixtures import family_cases
    from v4.prefix import ADAPTER_CONFIG_SHA256, ADAPTER_SHA256, LABELS, MODEL, REVISION, ROOT, STATES, sha
    from v5.joint import encode
    from v9 import atlas
    torch.backends.cuda.matmul.allow_tf32 = False
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, trust_remote_code=False)
    ids = [tok.encode(" " + l, add_special_tokens=False)[0] for l in LABELS]
    adapter = ROOT / "results/v2/qualification/adapter"
    for f, d in (("adapter_config.json", ADAPTER_CONFIG_SHA256), ("adapter_model.safetensors", ADAPTER_SHA256)):
        assert sha((adapter / f).read_bytes()) == d, "adapter changed"
    base = Qwen3_5ForConditionalGeneration.from_pretrained(MODEL, revision=REVISION, dtype=torch.float32, use_safetensors=True).eval().to("cuda")
    model = PeftModel.from_pretrained(base, adapter, is_trainable=False).eval()
    lm = base.model.language_model
    m = Hooked(lambda x: model(input_ids=x, use_cache=False, logits_to_keep=1).logits[:, -1], lm.layers, lm.norm, base.lm_head, ids, "cuda")
    train = atlas.prepare(tok, "map"); map_groups = [train[k][0] for k in sorted(train)]
    grouped = {}
    for i, (family, domain) in enumerate(zip(*FRESH)):
        lead = ("Nothing starts until {req} are ready.", "This ticket depends on {req}.")[i // 4]
        layout = ("Cart contents\n{flags}", "Night shift notes\n{flags}", "Locker status\n{flags}", "Dock readings\n{flags}")[i % 4]
        for row in family_cases("removal-v14", family, domain, lead, layout):
            if row["pair"] < 2 and row["panel"] == "same_count":
                grouped.setdefault((family, row["pair"]), {})[row["local_key"], row["state"]] = encode(tok, row)[0]
    conds = [(k, s) for k in LABELS for s in STATES]
    fresh = [([grouped[f, p][c] for c in conds], [grouped[f, 1 - p][c] for c in conds]) for f, p in sorted(grouped)]
    def ask(q):
        t = tok.apply_chat_template([{"role": "user", "content": q}], tokenize=False, add_generation_prompt=True, enable_thinking=False) + "Answer:"
        return tok(t, add_special_tokens=False)["input_ids"]
    neutral = [ask(f"Which number is larger? A: {a}  B: {a + d}. Reply with one letter.") for a in range(3, 23) for d in (4, -2)]
    # the lens must reproduce the model's own output before anything is measured
    p, h = m.run(fresh[0][0]); assert np.abs(m.lens(h[23]) - p).max() < 1e-3, "lens does not match the model output"
    out = experiment(m, map_groups, fresh, neutral); out["verdict"] = verdict(out)
    out.update(model=MODEL, revision=REVISION, adapter_sha256=ADAPTER_SHA256, torch=torch.__version__, device=torch.cuda.get_device_name(0))
    json.dump(out, open(output, "w")); print(json.dumps(out["verdict"], indent=1))

if __name__ == "__main__":
    {"selftest": selftest, "torchtest": torchtest, "run": lambda: run(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
