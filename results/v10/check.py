#!/usr/bin/env python3
"""Check every numeric claim on the V10 page against its saved sources."""
import json
import re
from pathlib import Path

here = Path(__file__).resolve().parent
page = (here / 'README.md').read_text()
data = json.loads((here / 'v10.json').read_text())
r1 = (here / 'recheck.txt').read_text()
r2 = (here / 'recheck2.txt').read_text()
protocol = (here / '../../v10/PROTOCOL.md').read_text()
remaining = page

def require(s):
    global remaining
    if s not in remaining:
        raise SystemExit(f'Missing or changed claim: {s}')
    remaining = remaining.replace(s, '', 1)

def pct(x):
    return f'{100*x:.1f}%'

a = data['auroc']
require(f"AUROC, a measure of how well a score ranks missing answers above answerable ones, was {a['own']:.3f} for own word and {a['inside']:.3f} for inside. The gain was {data['gain']:.3f}, with a locked range of {data['range'][0]:.3f} to {data['range'][1]:.3f}.")
assert 'gain is at least 0.03' in protocol and 'wins by 0.03 to 0.08' in protocol
require('at least 0.03')
require('a win of 0.03 to 0.08')
m = re.search(r'missing refused ([\d.]+), good refused ([\d.]+)', r1)
assert m
require(f"refused {pct(float(m[1]))} of questions the paper doesn't answer and {pct(float(m[2]))} of those it does")
for line in r2.splitlines():
    m = re.fullmatch(r'good refused\s+([\d.]+)%: own catches ([\d.]+)%, inside ([\d.]+)%, difference ([+\-\d.]+) points \(([+\-\d.]+) to ([+\-\d.]+)\)', line)
    if m:
        q, own, inside, diff, low, high = m.groups()
        require(f'| {q}% | {own}% | {inside}% | {diff} ({low} to {high}) |')
assert len(re.findall(r'^good refused', r2, re.M)) == 5
locked = data['at_10_percent']
assert '10%' in protocol
require(f"Aimed at 10% good questions refused, own word gave {pct(locked['own']['good_refused'])} and inside gave {pct(locked['inside']['good_refused'])}. Their {pct(locked['own']['caught'])} and {pct(locked['inside']['caught'])} caught")
assert 'On 120 test questions' in protocol
require(f"block {data['block']}, last token, on 120 test questions")
require(f"refused {pct(data['before']['missing_refused'])} of missing and {pct(data['before']['good_refused'])} of good questions")
for row in data['surgery']:
    require(f"| {row['times']}x | {pct(row['good_refused'])} | {pct(row['missing_refused'])} | {pct(row['hand_raised_missing_refused'])} |")
require(f"Word match alone scored {a['match']:.3f} AUROC, lengths alone {a['lengths']:.3f}, and shuffled labels {a['shuffled']:.3f}.")
assert 'should be about 0.5' in protocol
require("it isn't exactly 0.5")
require(f"{data['test'][0]} missing and {data['test'][1]} answerable test questions")
# Names, citations, file names, and an approximate size are identifiers or context.
for literal in ['V10', 'Qwen3.5 4B', '230 MB', 'recheck2.py', 'recheck.py', 'check.py', '2023', '2310.11877', '2509.22449', '2021', '2021.naacl-main.365', '../../v10/PROTOCOL.md', '../../v10/kaggle_run.py', 'v10.json', 'recheck.py', 'recheck2.txt', 'check.py']:
    require(literal)
extra = re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)*', remaining)
if extra:
    raise SystemExit(f'Unchecked numbers on page: {extra}')
print('V10 page numeric claims match saved results.')
