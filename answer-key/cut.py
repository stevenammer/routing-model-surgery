"""The cutting. Reads weights, readout and prompts. Never reads key.json."""
import json, numpy as np
from prompts import rule, panel
def load(name, sigma=0.0, seed=0):
    z = np.load(f"weights_{name}.npz"); meta = json.load(open(f"meta_{name}.json")); g = np.random.default_rng(seed)
    P = {k: z[k].astype(np.float64) + (g.normal(0, sigma, z[k].shape) if sigma and k != "U" else 0) for k in z.files}
    return P, meta
def forward(P, meta, ids, edit=None):
    """ids [B,T]. edit = (sublayer, position, function(vectors[B,D]) -> vectors). Returns final residual and each sublayer's."""
    B, T = ids.shape
    x = P["token_embed|embeddings"][ids] + P["pos_embed|embeddings"][np.arange(T)][None]
    lin = lambda name, v: v @ P[name + "|w"] + (P[name + "|b"] if name + "|b" in P else 0)
    kept, n = [], 0
    def step(x, out):
        nonlocal n
        x = x + out
        if edit and edit[0] == n:
            x = x.copy(); x[:, edit[1]] = edit[2](x[:, edit[1]])
        kept.append(x); n += 1
        return x
    H, K = meta["heads"], meta["key"]
    for layer in range(meta["layers"]):
        a = f"transformer/layer_{layer}/attn/"
        q, k, v = [lin(a + s, x).reshape(B, T, H, -1) for s in ("query", "key", "value")]
        w = np.einsum("bthd,bThd->bhtT", q, k) / np.sqrt(K)
        w = np.exp(w - w.max(-1, keepdims=True)); w /= w.sum(-1, keepdims=True)
        o = np.einsum("bhtT,bThd->bthd", w, v).reshape(B, T, -1)
        x = step(x, lin(a + "linear", o))
        m = f"transformer/layer_{layer}/mlp/"
        x = step(x, lin(m + "linear_2", np.maximum(lin(m + "linear_1", x), 0)))
    return x, kept
def letters(P, meta, x):
    out = x[:, -1] @ P["U"]
    names = {j: l for l, j in meta["letters"].items()}
    return np.array([names[int(i)] for i in out.argmax(-1)])
def scale(delta, norm):
    return delta * (norm / np.maximum(np.linalg.norm(delta, axis=1), 1e-12))[:, None]
def measure(P, meta, rows, positions, arms_last=True):
    ids = lambda R: np.array([[meta["ids"][t] for t in r["tokens"]] for r in R])
    at = {(r["family"], r["pair"], r["rule"], r["state"]): r for r in rows}
    X = ids(rows); T = X.shape[1]; want = np.array([rule(r["tokens"]) for r in rows])
    base_x, mine = forward(P, meta, X); right = letters(P, meta, base_x) == want
    def donor(dk, ds):   # the other paraphrase, with rule and state chosen relative to each row
        return forward(P, meta, ids([at[r["family"], 1 - r["pair"], r["rule"] ^ dk, r["state"] ^ ds] for r in rows]))[1]
    def own(dk):
        return forward(P, meta, ids([at[r["family"], r["pair"], r["rule"] ^ dk, r["state"]] for r in rows]))[1]
    d_same, d_state, d_rule, d_both, h_rule = donor(0, 0), donor(0, 1), donor(1, 0), donor(1, 1), own(1)
    subs = len(mine); g = np.random.default_rng(110011)
    state = np.array([r["state"] for r in rows])
    def flips(b, pos, fn):
        x, _ = forward(P, meta, X, (b, pos, fn)); bad = right & (letters(P, meta, x) != want)
        return {"all": int(bad.sum()), "from_state0": int(bad[state == 0].sum()), "from_state1": int(bad[state == 1].sum())}
    out = {"right": [int(right[state == s].sum()) for s in (0, 1)], "swap": {}, "arms": {}}
    for pos in positions:
        out["swap"][pos] = [flips(b, pos, lambda v, b=b, pos=pos: d_state[b][:, pos]) for b in range(subs)]
    if arms_last:
        pos = T - 1
        for b in range(subs):
            d, dr, db, h, hr = d_same[b][:, pos], d_rule[b][:, pos], d_both[b][:, pos], mine[b][:, pos], h_rule[b][:, pos]
            route, letter = db - dr, dr - d
            n = np.linalg.norm(route, axis=1); length = np.linalg.norm(letter, axis=1)
            unit = route / np.maximum(n, 1e-12)[:, None]
            rnd = g.standard_normal(route.shape); rnd -= (rnd * unit).sum(1, keepdims=True) * unit
            E = {"decision": route, "letter": letter, "old_control": scale(dr - hr, n), "matched_control": scale(d - h, length),
                 "random_control": scale(rnd, n), "no_op": np.zeros_like(route), "matched_swap": d - h}
            for a, e in E.items():
                out["arms"].setdefault(a, []).append(flips(b, pos, lambda v, e=e: v + e))
    return out
if __name__ == "__main__":
    res = {}
    for name in ("one", "two"):
        P, meta = load(name)
        ref = json.load(open(f"ref_{name}.json"))
        rows = panel(1) + panel(2) + panel(3)
        x, _ = forward(P, meta, np.array([[meta["ids"][t] for t in r["tokens"]] for r in rows]))
        agree = int((letters(P, meta, x) == np.array(ref)).sum())
        print(name, "numpy forward agrees with Tracr on", agree, "of", len(ref))
        assert agree == len(ref)
        res[name] = {"A": measure(P, meta, panel(10), range(8)), "B": measure(P, meta, panel(20), range(8))}
    json.dump(res, open("cuts.json", "w"))
    noise = []
    for sigma in (0.001, 0.003, 0.01, 0.02, 0.03, 0.05, 0.1, 0.2):
        for seed in range(5):
            P, meta = load("one", sigma, 1000 + seed)
            noise.append(dict(sigma=sigma, seed=seed, **measure(P, meta, panel(10), [7])))
    json.dump(noise, open("noise.json", "w"))
