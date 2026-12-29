"""Recounts the table in README.md from rows.jsonl."""
import json, os, re
os.chdir(os.path.dirname(os.path.abspath(__file__))); R = [json.loads(l) for l in open("rows.jsonl")]; X = {(r["id"], r["way"][0]): r for r in R}
ids = sorted({r["id"] for r in R}); files = [i for i in ids if X[i, "A"]["names_a_file"]]
get = lambda i, w: X.get((i, w)) or X[i, {"B": "A", "C": "A", "E": "D"}[w]]  # jobs with no file were run once for identical prompts
names = {"A": "Original placeholder path", "B": "Real path", "C": "Code opens files", "D": "Code opens files, thinking on", "E": "Real path, thinking on"}; page = open("README.md").read()
assert len(ids) == 102 and len(files) == 66
for w, n in names.items():
    a, b = (sum(get(i, w)["right_blind"] for i in S) for S in (ids, files)); row = [c.strip() for c in re.search(rf"^\| {re.escape(n)} \|(.*)\|$", page, re.M).group(1).split("|")]
    assert [row[0], row[2]] == [str(a), str(b)], (n, a, b, row); c = sum(get(i, w)["right_checks"] for i in ids); print(f"{n}: {a} of 102 blind, {c} by the authors' checks, {b} of 66 with a file")
assert all(X[i, "B"]["answer"] == X[i, "C"]["answer"] for i in files); print("Real path and code opens gave the same words on all 66 file jobs")
