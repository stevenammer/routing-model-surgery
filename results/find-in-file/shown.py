"""shown.py train|dev : how often is the paragraph with the answer in what the model gets shown? Same space for every method."""
import json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import find
part = sys.argv[1]; D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"data/x/qasper-{part}-v0.3.json")))
def full(p): return "\n\n".join([p["title"], p["abstract"], *("\n".join([s["section_name"] or "", *s["paragraphs"]]) for s in p["full_text"])])
def cases():
    for pid, p in D.items():
        t = full(p)
        if len(t) <= 7500: continue
        for q in p["qas"]:
            E = []
            for a in q["answers"]:
                a = a["answer"]; ev = [x for x in a["evidence"] if x.strip()]
                if a["unanswerable"] or not ev or any(x.startswith("FLOAT SELECTED") for x in ev) or not all(x in t for x in ev): continue
                E.append(ev)
            if E: yield pid, t, q, E
def even(t, goal, room=7500):  # control: same number of characters, spread evenly, no looking
    n = 8; w = (room - 200) // n; step = (len(t) - w) / (n - 1)
    return "\n[left out]\n".join(t[int(i * step):int(i * step) + w] for i in range(n))
def flat(x): return re.sub(r"\s+", " ", x)
def score(method, C):
    any_, all_, size = [], [], 0
    for pid, t, q, E in C:
        s = method(t, f"Read ~/papers/{pid}.txt and answer this: {q['question']}"); size += len(s); s = flat(s)
        # a paragraph can be cut across a gap: it counts when at least 80% of its sentences are there
        def there(par): S = [x for x in re.split(r"(?<=[.?!]) ", flat(par).strip()) if len(x) > 15] or [flat(par).strip()]; return sum(x in s for x in S) / len(S) >= .8
        any_.append(any(there(x) for ev in E for x in ev)); all_.append(any(all(there(x) for x in ev) for ev in E))
    return any_, all_, size / len(C)
if __name__ == "__main__":
    C = list(cases()); print(part, len(C), "questions,", len({c[0] for c in C}), "papers")
    if part == "train":
        random.Random(1228).shuffle(C); C = C[:700]
        M = {"today": lambda t, g: find.head_and_tail(t), "even": even}
        for size in (400, 600, 900):
            for near in (0, .3, .6): M[f"find size={size} near={near}"] = lambda t, g, a=size, n=near: find.best_parts(t, g, size=a, near=n)
        M["find head=0"] = lambda t, g: find.best_parts(t, g, head=0, tail=0); M["find head=2400"] = lambda t, g: find.best_parts(t, g, head=2400)
        M["find b=.75"] = lambda t, g: find.best_parts(t, g, b=.75)
    else: M = {"today": lambda t, g: find.head_and_tail(t), "even": even, "find": find.best_parts}
    R = {}
    for name, m in M.items(): R[name] = score(m, C); print(f"{name:26} some of the answer's evidence {sum(R[name][0])/len(C):6.1%} | all of it {sum(R[name][1])/len(C):6.1%} | {R[name][2]:.0f} characters shown", flush=True)
    if part == "dev":
        for j, w in ((0, "some"), (1, "all")):
            a, b = R["today"][j], R["find"][j]; won = sum(y and not x for x, y in zip(a, b)); lost = sum(x and not y for x, y in zip(a, b))
            by = {}
            for c, x, y in zip(C, a, b): by.setdefault(c[0], []).append(y - x)
            K = list(by); r = random.Random(7); B = sorted((lambda S: sum(map(sum, S)) / sum(map(len, S)))([by[r.choice(K)] for _ in K]) for _ in range(4000))
            print(w, f"find has it and today doesn't: {won}; the other way: {lost}; gain {sum(b)/len(C)-sum(a)/len(C):+.1%}, 95% range {B[100]:+.1%} to {B[3899]:+.1%} (papers resampled)")
