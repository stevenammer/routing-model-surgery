"""Compile both programs, write the answer key from the compiler's labels, export plain weights."""
import json, hashlib, itertools, numpy as np
from tracr.compiler import compiling
from tracr.rasp import rasp
from prompts import rule, panel
VOCAB = {"p", "q", "x", "y", "u", "v", "w"}
def has(ch, name):
    n = rasp.SelectorWidth(rasp.Select(rasp.tokens, rasp.tokens, lambda k, q, ch=ch: k == ch)).named("count_" + name)
    return rasp.Map(lambda c: c > 0, n).named("has_" + name)
def rule_token():
    at1 = rasp.Select(rasp.indices, rasp.indices, lambda k, q: k == 0)
    return rasp.Aggregate(at1, rasp.tokens).named("ruletok")
def one_route():
    d = rasp.SequenceMap(lambda a, b: "H" if a and b else "T", has("x", "x"), has("y", "y")).named("decision")
    return rasp.SequenceMap(lambda r, d: "A" if (d == "H") == (r == "p") else "B", rule_token(), d).named("letter"), ["decision"]
def two_routes():
    d1 = rasp.SequenceMap(lambda a, b: "H" if a and b else "T", has("x", "x"), has("y", "y")).named("decision1")
    # second route: same answer, computed through extra steps so it lands later
    k = rasp.SelectorWidth(rasp.Select(rasp.tokens, rasp.tokens, lambda k, q: k == "y")).named("count_y2")
    k2 = rasp.Map(lambda c: "Y" if c > 0 else "N", k).named("y2a")
    k3 = rasp.SequenceMap(lambda f, b: "Z" if (f == "Y" and b) else "N", k2, has("x", "x2")).named("y2b")
    d2 = rasp.Map(lambda z: "H" if z == "Z" else "T", k3).named("decision2")
    both = rasp.SequenceMap(lambda a, b: "H" if "H" in (a, b) else "T", d1, d2).named("either")
    return rasp.SequenceMap(lambda r, d: "A" if (d == "H") == (r == "p") else "B", rule_token(), both).named("letter"), ["decision1", "decision2", "either"]

key = {}
for name, make in (("one", one_route), ("two", two_routes)):
    prog, nodes = make()
    m = compiling.compile_rasp_to_model(prog, vocab=VOCAB, max_seq_len=8, compiler_bos="BOS")
    rows = panel(1) + panel(2) + panel(3)
    outs = [m.apply(r["tokens"]) for r in rows]
    ok = sum(o.decoded[-1] == rule(r["tokens"]) for o, r in zip(outs, rows))
    labels = list(m.residual_labels)
    where = {}
    for node in nodes + ["ruletok", "letter"]:
        dims = [i for i, l in enumerate(labels) if __import__("re").sub(r"_\d+$", "", l.split(":")[0]) == node]
        assert dims, (node, sorted({l.split(":")[0] for l in labels}))
        first, positions = None, set()
        for o in outs:
            for b, lo in enumerate(o.layer_outputs):
                nz = np.nonzero(np.abs(np.array(lo[0])[:, dims]).max(1) > 0.5)[0]
                if len(nz):
                    if first is None or b < first: first = b
                    if b == first: positions |= set(map(int, nz))
        where[node] = {"sublayer": first, "positions": sorted(positions), "dims": len(dims)}
    json.dump(labels, open(f"labels_{name}.json", "w"))
    P = m.params; flat = {f"{mod}|{k}": np.array(v) for mod, d in P.items() for k, v in d.items()}
    enc = m.output_encoder.encoding_map          # letter -> output column
    U = np.zeros((len(labels), len(enc)), np.float32)
    for letter, j in enc.items():
        hits = [i for i, l in enumerate(labels) if __import__("re").sub(r"_\d+:", ":", l) == f"letter:{letter}"]
        assert len(hits) == 1, (letter, hits); U[hits[0], j] = 1
    letters = {str(k): int(v) for k, v in enc.items()}
    cfg = m.model_config
    meta = dict(layers=cfg.num_layers, heads=cfg.num_heads, key=cfg.key_size, causal=cfg.causal, layer_norm=cfg.layer_norm,
                act=cfg.activation_function.__name__ if hasattr(cfg.activation_function, "__name__") else "relu",
                letters=letters, ids={**{t: int(m.input_encoder.encode(["BOS", t])[1]) for t in sorted(VOCAB)}, "BOS": int(m.input_encoder.encode(["BOS"])[0])})
    np.savez(f"weights_{name}.npz", U=U, **flat)
    json.dump(meta, open(f"meta_{name}.json", "w"))
    # reference letters from Tracr itself, to check the plain-numpy forward pass
    json.dump([o.decoded[-1] for o in outs], open(f"ref_{name}.json", "w"))
    key[name] = dict(sublayers=2 * cfg.num_layers, correct=ok, of=len(rows), where=where)
    print(name, key[name], meta["act"], "params", sorted({k.split("|")[0] for k in flat})[:5])
json.dump(key, open("key.json", "w"), indent=1)
