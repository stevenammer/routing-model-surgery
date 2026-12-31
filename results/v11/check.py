#!/usr/bin/env python3
"""Check the page's numbers against the saved run, recount and rules."""
import json
import re
from pathlib import Path

here = Path(__file__).resolve().parent
page = (here / 'README.md').read_text()
data = json.loads((here / 'v11.json').read_text())
recount = (here / 'recount.txt').read_text()
rules = (here / '../../v11/PROTOCOL.md').read_text()
remaining = page

def require(text):
    global remaining
    if text not in remaining:
        raise SystemExit(f'Missing or changed claim: {text}')
    remaining = remaining.replace(text, '', 1)

summary = data['summary']
assert all(summary[k] for k in ('q1_decision_at_14', 'q2_letter_at_15', 'q3_stored_vector'))
assert 'at least 16 of 64 flips' in rules and 'fewer than 4 of 64' in rules
assert 'at least 48 of 64' in rules and '64 recipients' in rules
assert 'one T4' in rules and 'Families 600 to 607' in rules
assert 'Qwen3.5-0.8B' in rules
assert 'Q1 True Q2 True Q3 True' in recount
require('# V11.')
require('block 14. One block later')
require('out of 64 prompts')
for b in range(12, 18):
    rows = [r for r in data['rows'] if r['block'] == b]
    rule = [r for r in data['rule_swap'] if r['block'] == b]
    arms = ('route', 'letter', 'sham', 'random', 'no_op')
    counts = [sum(r['base'] < 0 < r['arms'][a] for r in rows) for a in arms]
    swap = sum(r['base'] < 0 < r['swapped'] for r in rule)
    assert len(rows) == len(rule) == 64
    assert counts == [summary['blocks'][str(b)]['flips'][a] for a in arms]
    assert swap == summary['rule_swap_flips'][str(b)]
    recount_row = next(line for line in recount.splitlines() if re.match(rf'^\s*{b}\s', line))
    vals = list(map(int, recount_row.split()))
    assert vals[:7] == [b, len(rows), *counts] and vals[-1] == swap
    require('| ' + ' | '.join(map(str, [b, *counts, swap])) + ' |')
f14 = summary['blocks']['14']['flips']; f15 = summary['blocks']['15']['flips']
require(f"Q1, block 14: yes. The decision edit flipped {f14['route']}, above the bar of 16, and the letter edit flipped {f14['letter']}, below the bar of 4.")
require(f"Q2, block 15: yes. The letter edit flipped {f15['letter']}, above the bar of 48, and the decision edit flipped {f15['route']}, below the bar of 4.")
require(f"Q3: yes. One stored vector, the average local-to-escalate difference from V9's map families, was added to fresh prompts. It flipped {f14['stored_right']} the right way, above the bar of 48, and {f14['stored_wrong']} the wrong way, below the bar of 4.")
assert '14  64 61 0 0 0 0 63 0 64' in recount
require('flipped 64 of 64 through block 14 and 0 from block 15 on')
require('block 15, a full-attention block')
assert all(summary['other_prompts'][x] == {'n': 64, 'right': 64, 'stored_right': 63, 'stored_wrong': 0} for x in ('main', 'irrelevant'))
for panel in ('main', 'irrelevant'):
    rows = [r for r in data['other_prompts'] if r['panel'] == panel]
    assert len(rows) == sum(r['base'] < 0 for r in rows) == 64
    assert sum(r['base'] < 0 < r['stored_right'] for r in rows) == 63
    assert f'other prompts {panel} 64 right before 64 stored right way 63 wrong way 0' in recount
require('On 64 prompts where only the needed flag differs and 64 where only an irrelevant one differs')
require('flipped 63 of 64 on each')
overlap = (here / 'overlap.txt').read_text()
assert '34 if the order of the two required flags is ignored' in overlap and '64 test prompts' in overlap
assert 'new layout, block 14: 30 prompts, decision edit 29, letter edit 0' in overlap and 'new layout, block 15: 30 prompts, decision edit 0, letter edit 23' in overlap
require('34 of the 64 prompts share a layout with a training prompt. On the other 30, the decision edit still flipped 29 at block 14 and the letter edit flipped 23 at block 15')
require('one 0.8B model with one trained adapter, invented prompts, 8 families')
for identifier in ('2407.15018', '2504.13151', '2601.03914'):
    assert identifier in rules
    require(f'[{identifier}](https://arxiv.org/abs/{identifier})')
require('../v14/README.md')
require('../../v11/PROTOCOL.md')
require('../../v11/single.py')
require('v11.json')
extra = re.findall(r'(?<![A-Za-z])\d+(?:\.\d+)*', remaining)
if extra:
    raise SystemExit(f'Unchecked numbers on page: {extra}')
print('V11 page numeric claims match saved results, recount and rules.')
