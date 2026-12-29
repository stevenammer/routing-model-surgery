"""score.py FOLDER : scores the answers by PART2.md."""
import collections, glob, json, os, random, re, string, sys
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H + "/data/x/qasper-dev-v0.3.json"))
def tidy(s): return " ".join(re.sub(r"\b(a|an|the)\b", " ", "".join(c for c in s.lower() if c not in set(string.punctuation))).split())
def f1(p, t):
    p, t = tidy(p).split(), tidy(t).split(); n = sum((collections.Counter(p) & collections.Counter(t)).values())
    return 2 * n / (len(p) + len(t)) if n else 0.0
def ref(a): return "Unanswerable" if a["unanswerable"] else ", ".join(a["extractive_spans"]) if a["extractive_spans"] else a["free_form_answer"] if a["free_form_answer"] else "Yes" if a["yes_no"] else "No"
REF = {q["question_id"]: [ref(a["answer"]) for a in q["answers"]] for p in D.values() for q in p["qas"]}
quiet = lambda a: bool(re.search(r"\bnot said\b", a, re.I)) or not a.strip()
def said(a): return "Unanswerable" if quiet(a) else a
def gap(R, a, b, ids, paper):  # b minus a, whole papers resampled
    by = collections.defaultdict(list); [by[paper[i]].append(R[b][i] - R[a][i]) for i in ids]; K = list(by); r = random.Random(7)
    B = sorted((lambda S: sum(map(sum, S)) / sum(map(len, S)))([by[r.choice(K)] for _ in K]) for _ in range(3000)); return sum(map(sum, by.values())) / len(ids), B[75], B[2924]
if __name__ == "__main__":
    for path in sorted(glob.glob(sys.argv[1] + "/answers-*.jsonl")):
        rows = [json.loads(l) for l in open(path)]; bad = [r for r in rows if "failed" in r]; rows = [r for r in rows if "failed" not in r]; paper = {r["id"]: r["paper"] for r in rows}
        A = collections.defaultdict(dict); N = collections.defaultdict(dict); T = collections.defaultdict(list); looked = [r for r in rows if r.get("looked")]
        for r in rows:
            T[r["arm"]].append(r["read"])
            if r["kind"] == "answer": A[r["arm"]][r["id"]] = max(f1(said(r["a"]), t) for t in REF[r["id"]])
            else: N[r["arm"]][r["id"]] = 0.0 if quiet(r["a"]) else 1.0
        ids = sorted(set.intersection(*(set(v) for v in A.values()))); no = sorted(set.intersection(*(set(v) for v in N.values()))); raw = {(r["id"], r["arm"]): r["a"] for r in rows}
        print(f"\n{rows[0]['model']}: {len(ids)} questions with an answer, {len(no)} without; {len(bad)} failed calls")
        for arm in ("none", "today", "find", "asks", "exact"):
            print(f"  {arm:6} score {100*sum(A[arm][i] for i in ids)/len(ids):5.1f} | said NOT SAID {sum(quiet(raw[i, arm]) for i in ids)/len(ids):5.1%}" + (f" | made something up when the paper doesn't say {sum(N[arm][i] for i in no)/len(no):5.1%}" if arm in N else " " * 0) + f" | read {sum(T[arm])/len(T[arm]):.0f} tokens")
        for a, b in (("today", "find"), ("today", "asks"), ("find", "asks")):
            g, lo, hi = gap(A, a, b, ids, paper); n, nlo, nhi = gap(N, a, b, no, paper); print(f"  {b} over {a}: {100*g:+.1f} points ({100*lo:+.1f} to {100*hi:+.1f}) | making things up {100*n:+.1f} points ({100*nlo:+.1f} to {100*nhi:+.1f})")
        print(f"  asked to look on {sum(r['arm']=='asks' and r['kind']=='answer' for r in looked)} of {len(ids)} answerable questions")
