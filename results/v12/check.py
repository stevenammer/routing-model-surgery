#!/usr/bin/env python3
"""Verify locked files, saved outputs and the page's numerical claims."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
here = root / 'results/v12'
def run(*args):
    return subprocess.check_output([sys.executable, *args], cwd=root, text=True)
assert run('v12/score.py', 'results/v12') == (here / 'score.txt').read_text(), 'score differs'
assert run('results/v12/recount.py') == (here / 'recount.txt').read_text(), 'recount differs'
for line in (root / 'v12/LOCKED.sha256').read_text().splitlines():
    digest, name = line.split('  ', 1)
    assert hashlib.sha256((root / 'v12' / name).read_bytes()).hexdigest() == digest, name
page = (here / 'README.md').read_text()
recount = (here / 'recount.txt').read_text()
# Tie each table row to independently counted raw rows and the scorer verdict.
sys.path.insert(0, str(root))
from v12.score import COPIES, load, verdicts
copies = {n: load(here, n)[0] for n in COPIES}
assert verdicts(copies) == ('YES', "CAN'T TELL")
places = ['Original blocks', 'Original blocks', 'All MLPs', 'All MLPs', 'Early MLPs', 'Early MLPs']
for name, place in zip(COPIES, places):
    c = copies[name]
    section = recount.split('\n' + name + ':', 1)[1].split('\n\n', 1)[0]
    def row(b):
        m = re.search(r'^  ' + str(b) + r': (.+) \| (.+)$', section, re.M)
        assert m
        return list(map(int, m[1].split())), list(map(int, m[2].split()))
    a, na = row(14); b, nb = row(15)
    worst = int(re.search(r'worst same-decision control: (\d+)', section)[1])
    hand = str(c['handover']) if c['handover'] else 'None'
    usable = 'Yes' if c['usable'] else 'No'
    line = f"| {name} | {place} | {sum(c['right'].values())} | {a[0]} / {b[0]} | {a[1]} / {b[1]} | {a[6]} / {b[6]} | {worst} | {hand} | {usable} |"
    assert line in page, line
    assert f'| {name} | {na[0]} / {na[1]} | {nb[0]} / {nb[1]} |' in page
numbers = re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)*', re.sub(r'\]\([^)]*\)', ']', page))
EXPECTED = ['2', '1', '1', '2', '15', '60', '2', '15', '5', '8', '4', '1', '17', '64', '15', '26', '16', '18', '62', '19', '64', '64', '0', '11', '14', '15', '14', '15', '14', '15', '1', '64', '61', '0', '0', '48', '64', '0', '0', '15', '2', '64', '64', '0', '0', '61', '64', '0', '1', '15', '1', '64', '64', '0', '0', '56', '64', '1', '5', '15', '2', '64', '64', '0', '0', '62', '64', '0', '8', '15', '1', '64', '44', '0', '0', '17', '64', '0', '0', '2', '64', '64', '0', '0', '60', '64', '0', '1', '15', '14', '0', '15', '15', '64', '14', '0', '1', '15', '12', '30', '14', '15', '1', '30', '0', '0', '21', '2', '30', '0', '0', '27', '1', '30', '0', '0', '26', '2', '30', '0', '0', '29', '1', '23', '0', '0', '6', '2', '30', '0', '0', '28', '15']
assert numbers == EXPECTED, 'unverified page numbers changed'
print('PASS: V12 scores, recount, locked files and page numbers')
