"""Recounts every number on this page from rows.jsonl. Standard library only."""
import json, math
from pathlib import Path
H = Path(__file__).resolve().parent; D = [json.loads(l) for l in open(H / 'rows.jsonl')]; page = (H / 'README.md').read_text() if (H / 'README.md').exists() else ''
def count(m, s, f=lambda r: r['right'], files=True): return sum(f(r) for r in D if r['model'] == m and r['setup'] == s and (r['names_a_file'] or not files))
def sign(m):
    a, b = ({r['job']: r['right'] for r in D if r['model'] == m and r['setup'] == s and r['names_a_file']} for s in ('original', 'code_opens'))
    up, down = sum(b[j] > a[j] for j in a), sum(a[j] > b[j] for j in a); n = up + down
    return up, down, min(1, 2 * sum(math.comb(n, k) for k in range(min(up, down) + 1)) / 2 ** n) if n else 1
for m, name in (('gemini-3.5-flash-lite', 'Gemini 3.5 Flash-Lite'), ('gemini-3.8-flash', 'Gemini 3.8 Flash')):
    row = f"| {name} | {count(m, 'original')} | {count(m, 'code_opens')} | {count(m, 'original', files=False)} | {count(m, 'code_opens', files=False)} |"; print(row, sign(m), 'guessed home folder', count(m, 'original', lambda r: r['first_path_asked_for'] == 'guessed_home_folder'))
    assert not page or row in page, row
assert count('gemini-3.5-flash-lite', 'original', lambda r: r['first_path_asked_for'] == 'guessed_home_folder') == 64 and count('gemini-3.8-flash', 'original', lambda r: r['first_path_asked_for'] == 'guessed_home_folder') == 3
