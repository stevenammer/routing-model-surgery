"""V10: is "not in the text" readable inside Qwen3.5 4B, and does it beat the model's own word? Public data only."""
import base64, collections, hashlib, json, os, random, re, subprocess, sys, urllib.request
import numpy as np
OUT = os.environ.get("V10_OUT", "/kaggle/working/"); find = type(sys)("find"); exec(base64.b64decode("IiIiU2hvdyBhIG1vZGVsIHRoZSBwYXJ0cyBvZiBhIGxvbmcgZmlsZSB0aGF0IGZpdCBpdHMgdGFzaywgaW4gdGhlIHNhbWUgc3BhY2UgYXMgdGhlIHN0YXJ0LWFuZC1lbmQgY3V0IHVzZWQgdG9kYXkuIE5vIG1vZGVsIG5lZWRlZC4iIiIKaW1wb3J0IG1hdGgsIHJlClNUT1AgPSBzZXQoImEgYW4gYW5kIGFueSBhcmUgYXMgYXQgYmUgYmVlbiBiZWluZyBidXQgYnkgY2FuIGNvdWxkIGRpZCBkbyBkb2VzIGVhY2ggZmlsZSBmaW5kIGZvciBmcm9tIGdpdmUgaGFkIGhhcyBoYXZlIGhvdyBpIGlmIGluIGludG8gaXMgaXQgaXRzIGxpc3QgbG9vayBtZSBtb3JlIG1vc3QgbXkgbmFtZSBvZiBvbiBvbmUgb3BlbiBvciBvdXIgb3V0IHBsZWFzZSByZWFkIHNheSBzaG93IHNvbWUgc3VjaCB0ZWxsIHRoYW4gdGhhdCB0aGUgdGhlaXIgdGhlbSB0aGVuIHRoZXJlIHRoZXNlIHRoZXkgdGhpcyB0aG9zZSB0byB1cCB1cyB1c2UgdXNlZCB1c2luZyB3YXMgd2Ugd2VyZSB3aGF0IHdoYXQncyB3aGVuIHdoZXJlIHdoaWNoIHdobyB3aG9tIHdoeSB3aWxsIHdpdGggd291bGQgeW91IHlvdXIgYWJvdXQgYW5zd2VyIHF1ZXN0aW9uIGFjY29yZGluZyBkb2N1bWVudCBwYXBlciB0ZXh0IHR4dCBtZCByZXN1bHQgcmVzdWx0cyIuc3BsaXQoKSkKCmRlZiBoZWFkX2FuZF90YWlsKHRleHQsIGhlYWQ9NjAwMCwgdGFpbD0xNTAwKTogICMgdG9kYXkncyBydWxlLCBjb3BpZWQgZnJvbSBtYWxjb2xtL2FnZW50L2ZyZWVfZmlyc3QucHkKICAgIHJldHVybiB0ZXh0IGlmIGxlbih0ZXh0KSA8PSBoZWFkICsgdGFpbCBlbHNlIGYie3RleHRbOmhlYWRdfVxuW3tsZW4odGV4dCkgLSBoZWFkIC0gdGFpbH0gY2hhcmFjdGVycyBsZWZ0IG91dCBoZXJlXVxue3RleHRbLXRhaWw6XX0iCgpkZWYgc3RlbSh3KToKICAgIGZvciBlbmQgaW4gKCJhdGlvbnMiLCAiYXRpb24iLCAiaW5ncyIsICJpbmciLCAiaWVzIiwgImllZCIsICJlcnMiLCAiZXIiLCAiZWQiLCAiZXMiLCAicyIsICJlIik6CiAgICAgICAgaWYgdy5lbmRzd2l0aChlbmQpIGFuZCBsZW4odykgLSBsZW4oZW5kKSA+PSA0OiByZXR1cm4gd1s6LWxlbihlbmQpXQogICAgcmV0dXJuIHcKZGVmIHdvcmRzKHQpOiByZXR1cm4gW3N0ZW0odykgZm9yIHcgaW4gcmUuZmluZGFsbChyIlthLXowLTldKyIsIHQubG93ZXIoKSldCmRlZiBhc2tlZChnb2FsKToKICAgIGdvYWwgPSByZS5zdWIociIoPzwhXHcpfj8vW1x3Li9+LV0rIiwgIiAiLCBnb2FsKQogICAgcmV0dXJuIHtzdGVtKHcpIGZvciB3IGluIHJlLmZpbmRhbGwociJbYS16MC05XSsiLCBnb2FsLmxvd2VyKCkpIGlmIHcgbm90IGluIFNUT1AgYW5kIChsZW4odykgPiAxIG9yIHcuaXNkaWdpdCgpKX0KCmRlZiBwaWVjZXModGV4dCwgc2l6ZSk6CiAgICAiIiIoc3RhcnQsIGVuZCkgb2YgcGFzc2FnZXMgdXAgdG8gYHNpemVgLCBjdXQgYXQgbGluZSBlbmRzLCBvciBhdCBzZW50ZW5jZSBlbmRzIG9yIHNwYWNlcyB3aGVuIGEgbGluZSBpcyBsb25nZXIuIiIiCiAgICBvdXQsIHN0YXJ0ID0gW10sIDAKICAgIHdoaWxlIHN0YXJ0IDwgbGVuKHRleHQpOgogICAgICAgIGVuZCA9IG1pbihsZW4odGV4dCksIHN0YXJ0ICsgc2l6ZSkKICAgICAgICBpZiBlbmQgPCBsZW4odGV4dCk6CiAgICAgICAgICAgIHdpbmRvdyA9IHRleHRbc3RhcnQ6ZW5kXQogICAgICAgICAgICBjdXQgPSBtYXgod2luZG93LnJmaW5kKCJcbiIpLCAtMSkgKyAxCiAgICAgICAgICAgIGlmIGN1dCA8IHNpemUgLy8gMzogY3V0ID0gbWF4KHdpbmRvdy5yZmluZCgiLiAiKSwgd2luZG93LnJmaW5kKCI/ICIpLCB3aW5kb3cucmZpbmQoIiEgIikpICsgMgogICAgICAgICAgICBpZiBjdXQgPCBzaXplIC8vIDM6IGN1dCA9IHdpbmRvdy5yZmluZCgiICIpICsgMQogICAgICAgICAgICBpZiBjdXQgPj0gc2l6ZSAvLyAzOiBlbmQgPSBzdGFydCArIGN1dAogICAgICAgIG91dC5hcHBlbmQoKHN0YXJ0LCBlbmQpKTsgc3RhcnQgPSBlbmQKICAgIHJldHVybiBvdXQKCmRlZiBiZXN0X3BhcnRzKHRleHQsIGdvYWwsIHJvb209NzUwMCwgaGVhZD0xMjAwLCB0YWlsPTMwMCwgc2l6ZT05MDAsIGsxPTEuMiwgYj0wLjUsIG5lYXI9MC4zKToKICAgIGlmIGxlbih0ZXh0KSA8PSByb29tOiByZXR1cm4gdGV4dAogICAgd2FudCA9IGFza2VkKGdvYWwpOyBQID0gcGllY2VzKHRleHQsIHNpemUpOyBXID0gW3dvcmRzKHRleHRbczplXSkgZm9yIHMsIGUgaW4gUF07IG4gPSBsZW4oUCk7IG1lYW4gPSBzdW0obWFwKGxlbiwgVykpIC8gbiBvciAxCiAgICBzZWVuID0ge3c6IHN1bSh3IGluIHNldCh4KSBmb3IgeCBpbiBXKSBmb3IgdyBpbiB3YW50fQogICAgaWYgbm90IGFueShzZWVuLnZhbHVlcygpKTogcmV0dXJuIGhlYWRfYW5kX3RhaWwodGV4dCwgcm9vbSAqIDQgLy8gNSwgcm9vbSAvLyA1KSAgIyBub3RoaW5nIHRvIGxvb2sgZm9yOiB0b2RheSdzIHJ1bGUKICAgIG93biA9IFtzdW0obWF0aC5sb2coMSArIChuIC0gc2Vlblt3XSArIC41KSAvIChzZWVuW3ddICsgLjUpKSAqIChjIDo9IHguY291bnQodykpICogKGsxICsgMSkgLyAoYyArIGsxICogKDEgLSBiICsgYiAqIGxlbih4KSAvIG1lYW4pKSBmb3IgdyBpbiB3YW50IGlmIHNlZW5bd10pIGZvciB4IGluIFddCiAgICBzY29yZSA9IFtvd25baV0gKyBuZWFyICogbWF4KG93bltpIC0gMV0gaWYgaSBlbHNlIDAsIG93bltpICsgMV0gaWYgaSArIDEgPCBuIGVsc2UgMCkgZm9yIGkgaW4gcmFuZ2UobildCiAgICBrZWVwID0ge2kgZm9yIGksIChzLCBlKSBpbiBlbnVtZXJhdGUoUCkgaWYgZSA8PSBoZWFkIG9yIHMgPj0gbGVuKHRleHQpIC0gdGFpbH07IHVzZWQgPSBzdW0oUFtpXVsxXSAtIFBbaV1bMF0gZm9yIGkgaW4ga2VlcCkKICAgIGZvciBpIGluIHNvcnRlZChyYW5nZShuKSwga2V5PWxhbWJkYSBpOiAoLXNjb3JlW2ldLCBpKSk6CiAgICAgICAgaWYgc2NvcmVbaV0gPD0gMDogYnJlYWsKICAgICAgICBjb3N0ID0gUFtpXVsxXSAtIFBbaV1bMF0KICAgICAgICBpZiBpIG5vdCBpbiBrZWVwIGFuZCB1c2VkICsgY29zdCA8PSByb29tIC0gNDAwOiBrZWVwLmFkZChpKTsgdXNlZCArPSBjb3N0CiAgICBmb3IgaSBpbiByYW5nZShuKTogICMgd29yZHMgcmFuIG91dCBiZWZvcmUgdGhlIHNwYWNlIGRpZDogZmlsbCBmcm9tIHRoZSBzdGFydAogICAgICAgIGNvc3QgPSBQW2ldWzFdIC0gUFtpXVswXQogICAgICAgIGlmIGkgbm90IGluIGtlZXAgYW5kIHVzZWQgKyBjb3N0IDw9IHJvb20gLSA0MDA6IGtlZXAuYWRkKGkpOyB1c2VkICs9IGNvc3QKICAgIG91dCwgYXQgPSBbXSwgMAogICAgZm9yIGkgaW4gc29ydGVkKGtlZXApOgogICAgICAgIHMsIGUgPSBQW2ldCiAgICAgICAgaWYgcyA+IGF0OiBvdXQuYXBwZW5kKGYiXG5be3MgLSBhdH0gY2hhcmFjdGVycyBsZWZ0IG91dCBoZXJlXVxuIikKICAgICAgICBvdXQuYXBwZW5kKHRleHRbczplXSk7IGF0ID0gZQogICAgaWYgYXQgPCBsZW4odGV4dCk6IG91dC5hcHBlbmQoZiJcblt7bGVuKHRleHQpIC0gYXR9IGNoYXJhY3RlcnMgbGVmdCBvdXQgaGVyZV1cbiIpCiAgICByZXR1cm4gIiIuam9pbihvdXQpCg==").decode(), find.__dict__)
DATA = ("https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz", "a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a"); MODEL = "Qwen/Qwen3.5-4B"
ASK = ("Answer the question about a research paper, using only what you're shown of it. Use as few words as you can: a name, a number, a short phrase, or yes or no. "
       "If what you're shown doesn't say, reply exactly: NOT SAID")
def paper(p): return "\n\n".join([p["title"], p["abstract"], *("\n".join([s["section_name"] or "", *s["paragraphs"]]) for s in p["full_text"])])
def questions(D):
    for pid, p in D.items():
        t = paper(p)
        if len(t) <= 7500: continue
        for q in p["qas"]:
            A = [a["answer"] for a in q["answers"]]; E = []
            for a in A:
                ev = [x for x in a["evidence"] if x.strip()]
                if a["unanswerable"] or not ev or any(x.startswith("FLOAT SELECTED") for x in ev) or not all(x in t for x in ev): continue
                E.append(ev)
            kind = "answer" if E else "nothing" if all(a["unanswerable"] for a in A) else None
            if kind: yield {"id": q["question_id"], "paper": pid, "text": t, "q": q["question"], "kind": kind, "evidence": E[0] if E else None}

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
