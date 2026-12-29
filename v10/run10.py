"""V10: is "not in the text" readable inside Qwen3.5 4B, and does it beat the model's own word? Public data only."""
import base64, collections, hashlib, json, os, random, re, subprocess, sys, urllib.request
import numpy as np
OUT = os.environ.get("V10_OUT", "/kaggle/working/"); find = type(sys)("find"); exec(base64.b64decode("@@FIND@@").decode(), find.__dict__)
DATA = ("https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz", "@@DATASHA@@"); MODEL = "Qwen/Qwen3.5-4B"
@@SHARED@@
def words(s): return set(re.findall(r"[a-z0-9]+", s.lower())) - set("the a an of to in is are was were do does did what which how they their it on for and or with by from this that be as at".split())
def build(D, limit=None):
    out = []
    for x in questions(D):
        shown = find.best_parts(x["text"], f"Read ~/papers/{x['paper']}.txt and answer this: {x['q']}")
        if x["kind"] == "answer" and not all(e in shown for e in x["evidence"]): continue
        q = words(x["q"]); match = max((len(q & words(p)) / max(1, len(q)) for p in re.split(r"\n\s*\n|\n", shown)), default=0)
        out.append({"id": x["id"], "paper": x["paper"], "y": int(x["kind"] == "nothing"), "q": x["q"], "shown": shown, "match": -match, "qlen": len(x["q"]), "tlen": len(shown)})
    return out
def split(train, dev):
    r = random.Random(10); papers = sorted({x["paper"] for x in train}); r.shuffle(papers); hold = set(papers[:round(.35 * len(papers))])
    miss = [x for x in train if x["y"]]; there = [x for x in train if not x["y"]]; r.shuffle(there); keep = miss + there[:3 * len(miss)]
    return [x for x in keep if x["paper"] not in hold], [x for x in keep if x["paper"] in hold] + dev
def auroc(s, y):
    s, y = np.asarray(s, float), np.asarray(y); o = np.argsort(s, kind="stable"); u, inv, c = np.unique(s, return_inverse=True, return_counts=True); rank = (np.cumsum(c) - (c - 1) / 2)[inv]
    n1 = y.sum(); n0 = len(y) - n1; return float((rank[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))
def probe(X, y, C):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, class_weight="balanced", max_iter=2000)).fit(X, y)
def choose(H, y, g, blocks, CS=(1e-4, 1e-3, 1e-2)):
    from sklearn.model_selection import GroupKFold
    folds = list(GroupKFold(5).split(y, y, g)); best = None
    for b in blocks:
        for C in CS:
            s = np.zeros(len(y))
            for a, t in folds: s[t] = probe(H[a, b], y[a], C).decision_function(H[t, b])
            a = auroc(s, y)
            if best is None or a > best[0] + 1e-9: best = (a, b, C, s)
    return best
def analyze(L, T, HL, HT):
    yl, yt = np.array([x["y"] for x in L]), np.array([x["y"] for x in T]); gl, gt = np.array([x["paper"] for x in L]), np.array([x["paper"] for x in T])
    cv, b, C, oof = choose(HL, yl, gl, range(HL.shape[1])); m = probe(HL[:, b], yl, C); S = {"own": ([x["own"] for x in L], [x["own"] for x in T]), "match": ([x["match"] for x in L], [x["match"] for x in T]), "inside": (oof, m.decision_function(HT[:, b]))}
    small = lambda X, k: np.array([[x[i] for i in k] for x in X], float)
    for name, k in (("lengths", ("qlen", "tlen")), ("own+match", ("own", "match"))): S[name] = (choose(small(L, k)[:, None], yl, gl, [0], (1.0,))[3], probe(small(L, k), yl, 1.0).decision_function(small(T, k)))
    shuffled = np.random.default_rng(3).permutation(yl); S["shuffled"] = (np.zeros(len(yl)), probe(HL[:, b], shuffled, C).decision_function(HT[:, b]))
    S = {k: (np.asarray(a, float), np.asarray(t, float)) for k, (a, t) in S.items()}; rows = collections.defaultdict(list); [rows[p].append(i) for i, p in enumerate(gt)]; P = sorted(rows); r = random.Random(10); boot = []
    while len(boot) < 2000:
        i = np.array([j for _ in P for j in rows[r.choice(P)]])
        if 0 < yt[i].sum() < len(i): boot.append([auroc(S[k][1][i], yt[i]) for k in ("own", "inside", "own+match")])
    B = np.array(boot); rng = lambda d: [float(np.sort(d)[50]), float(np.sort(d)[1949])]
    out = {"learn": [int(yl.sum()), int((1 - yl).sum())], "test": [int(yt.sum()), int((1 - yt).sum())], "block": int(b), "C": C, "cv_auroc": cv, "auroc": {k: auroc(t, yt) for k, (a, t) in S.items()}}
    g = out["gain"] = out["auroc"]["inside"] - out["auroc"]["own"]; lo, hi = out["range"] = rng(B[:, 1] - B[:, 0]); out["gain_over_own_match"] = [out["auroc"]["inside"] - out["auroc"]["own+match"], *rng(B[:, 1] - B[:, 2])]
    out["answer"] = "YES" if g >= .03 and lo > 0 else "NO" if hi < .03 else "CAN'T TELL"; out["at_10_percent"] = {}
    papers = sorted(set(gl)); random.Random(13).shuffle(papers); cal = np.isin(gl, papers[:round(.3 * len(papers))]); fit = ~cal; good = cal & (yl == 0)  # cutoffs come from learning papers the scored probe never saw
    sl, st = small(L, ("own", "match")), small(T, ("own", "match")); m1, m2 = probe(HL[fit, b], yl[fit], C), probe(sl[fit], yl[fit], 1.0)
    Q = {"own": (sl[:, 0], st[:, 0]), "match": (sl[:, 1], st[:, 1]), "inside": (m1.decision_function(HL[:, b]), m1.decision_function(HT[:, b])), "own+match": (m2.decision_function(sl), m2.decision_function(st))}
    for k, (a, t) in Q.items():
        v = np.sort(a[good]); cut = v[int(.9 * len(v))]; out["at_10_percent"][k] = {"caught": float((t[yt == 1] > cut).mean()), "good_refused": float((t[yt == 0] > cut).mean())}
    return out, b
def main():
    import torch, transformers
    from transformers import AutoTokenizer, Qwen3_5ForConditionalGeneration
    urllib.request.urlretrieve(DATA[0], "/tmp/q.tgz"); assert hashlib.sha256(open("/tmp/q.tgz", "rb").read()).hexdigest() == DATA[1]; subprocess.run("mkdir -p /tmp/q && tar xzf /tmp/q.tgz -C /tmp/q", shell=True, check=True)
    L, T = split(*(build(json.load(open(f"/tmp/q/qasper-{n}-v0.3.json"))) for n in ("train", "dev"))); assert not {x["paper"] for x in L} & {x["paper"] for x in T}
    print("learn", collections.Counter(x["y"] for x in L), "test", collections.Counter(x["y"] for x in T), flush=True)
    info = json.load(urllib.request.urlopen(f"https://huggingface.co/api/models/{MODEL}")); rev = info["sha"]; tok = AutoTokenizer.from_pretrained(MODEL, revision=rev)
    model = Qwen3_5ForConditionalGeneration.from_pretrained(MODEL, revision=rev, dtype=torch.float16, use_safetensors=True).eval().to("cuda"); layers = model.model.language_model.layers; NOT = tok.encode("NOT SAID", add_special_tokens=False)[0]; print(MODEL, rev, len(layers), "blocks, first token", repr(tok.decode([NOT])), flush=True)
    def look(x, block=None, add=None):
        text = tok.apply_chat_template([{"role": "system", "content": ASK}, {"role": "user", "content": f"<paper>\n{x['shown']}\n</paper>\n\nQuestion: {x['q']}"}], tokenize=False, add_generation_prompt=True, enable_thinking=False); ids = tok(text, add_special_tokens=False, return_tensors="pt").input_ids.to("cuda"); H = []; hs = []
        for b, l in enumerate(layers):
            def hook(m, a, o, b=b):
                if b == block: o = o.clone(); o[:, -1] += add
                H.append(o[0, -1].detach()); return o
            hs.append(l.register_forward_hook(hook))
        try:
            with torch.inference_mode(): v = model(input_ids=ids, use_cache=False, logits_to_keep=1).logits[0, -1].float()
        finally: [h.remove() for h in hs]
        assert torch.isfinite(v).all(), "non-finite"; p = torch.log_softmax(v, -1); rest = v.clone(); rest[NOT] = -1e9
        return torch.stack(H).float().cpu().numpy(), float(p[NOT]), float(v[NOT] - rest.max())
    def read(X, name):
        H = []
        for n, x in enumerate(X):
            h, x["own"], x["margin"] = look(x); H.append(h)
            if n % 200 == 0: print(name, n, "of", len(X), flush=True)
        H = np.stack(H); np.savez_compressed(OUT + f"{name}.npz", H=H.astype(np.float16)); json.dump([{k: v for k, v in x.items() if k not in ("shown", "q")} for x in X], open(OUT + f"{name}.json", "w")); return H
    HL, HT = read(L, "learn"), read(T, "test"); assert np.isfinite(HL).all() and np.isfinite(HT).all(); out, b = analyze(L, T, HL, HT); out.update(model=MODEL, revision=rev, torch=torch.__version__, transformers=transformers.__version__); print(json.dumps(out, indent=1), flush=True); json.dump(out, open(OUT + "v10.json", "w"), indent=1)
    y = np.array([x["y"] for x in L]); gap = torch.tensor(HL[y == 1, b].mean(0) - HL[y == 0, b].mean(0), dtype=torch.float16, device="cuda"); r = random.Random(12); S = r.sample([x for x in T if x["y"]], 60) + r.sample([x for x in T if not x["y"]], 60); out["surgery"] = []
    for k in (1, 2, 4):
        m = [look(x, b, k * gap)[2] for x in S]; miss, good = [np.mean([v > 0 for v, x in zip(m, S) if x["y"] == t]) for t in (1, 0)]
        lift = sorted((x["margin"] for x in S if not x["y"]), reverse=True); n = round(good * 60); cut = lift[n] if n < 60 else -1e9; hand = np.mean([x["margin"] > cut for x in S if x["y"]])
        out["surgery"].append({"times": k, "missing_refused": float(miss), "good_refused": float(good), "hand_raised_missing_refused": float(hand)}); print(out["surgery"][-1], flush=True); json.dump(out, open(OUT + "v10.json", "w"), indent=1)
    out["before"] = {t: float(np.mean([x["margin"] > 0 for x in S if x["y"] == v])) for t, v in (("missing_refused", 1), ("good_refused", 0))}; json.dump(out, open(OUT + "v10.json", "w"), indent=1); print("finished", flush=True)
if __name__ == "__main__":
    if "V10_OUT" not in os.environ: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "transformers==5.2.0"], check=True)
    main()
