"""Summarize the V9 receipt and check the published counts, offline."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
SPANS = ('facts', 'post_facts', 'rule', 'tail', 'final', 'after_facts')
BLOCKS = (5, 8, 11, 12, 13, 14, 15, 17, 23)


def flips(rows, arm):
    return sum(r['base'] < 0 < r['arms'][arm] for r in rows)


def edge(r):
    return r['arms']['route'] - max(r['base'], r['arms']['sham'], r['arms']['random'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = json.loads((HERE / 'receipt.json').read_text())
    atlas, confirm = data['atlas'], data['confirm']
    spots = defaultdict(list)
    for r in atlas:
        spots[r['block'], r['span']].append(r)
    pick = max((k for k in spots if k[1] != 'facts'),
               key=lambda k: (mean(map(edge, spots[k])), -k[0], -SPANS.index(k[1])))
    rows = []
    for b in BLOCKS:
        rows.append([b] + [flips(spots[b, s], arm) for s, arm in
                    (('facts', 'route'), ('final', 'route'), ('after_facts', 'route'), ('final', 'same_rule'))])
    for row in rows:
        print(' | '.join(map(str, row)))
    if not args.check:
        return
    page = (HERE / 'README.md').read_text()
    parsed = [[int(x.strip()) for x in line.strip().strip('|').split('|')]
              for line in page.splitlines() if re.fullmatch(r'\|\s*\d+\s*\|(?:\s*\d+\s*\|){4}', line)]
    assert parsed == rows, 'Page table differs from receipt'
    counts = {row[0]: row for row in rows}
    map_text = (f"Editing the flag words flips the decision through block 8, partly at block 11, and not at block 12.")
    assert counts[5][1] == counts[8][1] == len(spots[8, 'facts']) and 0 < counts[11][1] < len(spots[11, 'facts']) and counts[12][1] == 0 and map_text in page, 'Flag claim differs from receipt'
    assert all(counts[b][2] > len(spots[b, 'final']) / 2 for b in (13, 14)), 'Final-token route claim differs from receipt'
    assert all(flips(spots[b, 'final'], 'route') == 0 and flips(spots[b, 'final'], 'same_rule') == len(spots[b, 'final']) for b in range(15, 24)), 'Late letter claim differs from receipt'
    assert f"the same-rule edit flips {counts[15][4]} of {len(spots[15, 'final'])}, while the route edit flips none" in page, 'Late headline differs from receipt'
    assert f'Each cell is flips out of {len(spots[5, "facts"])} map cases.' in page, 'Table denominator differs from receipt'
    n = len(confirm)
    fams = {r['family'] for r in confirm}
    clean = [sum(r['base'] < 0 for r in confirm if r['state'] == state) for state in ('local', 'escalate')]
    by_rule = [mean(edge(r) for r in confirm if r['mapping'] == rule) for rule in ('A', 'B')]
    passed = (n == 64 and min(clean) >= 29 and max(abs(r['base'] - r['arms']['no_op']) for r in confirm) <= .0002
              and flips(confirm, 'route') >= 16 and mean(map(edge, confirm)) >= .5
              and min(by_rule) > 0 and sum(mean(edge(r) for r in confirm if r['family'] == f) > 0 for f in fams) >= 6)
    stored = [r for r in confirm if r['stored'] is not None]
    right = sum(r['base'] < 0 < r['stored'][0] for r in stored)
    wrong = sum(r['base'] < 0 < r['stored'][1] for r in stored)
    headline = (f"On {len(fams)} new families, the picked spot was everything after the flags at block {pick[0]}. "
                f"The route edit flipped {flips(confirm, 'route')} of {n}; random and same-decision controls flipped "
                f"{flips(confirm, 'random')} and {flips(confirm, 'sham')}. The gate {'passed' if passed else 'failed'}. "
                f"One stored vector from the map families flipped {right} of {len(stored)} the right way and {wrong} the wrong way.")
    assert pick[1] == 'after_facts' and headline in page, 'Page headline differs from receipt'
    assert f"The map looked at {len(spots)} spots." in page, 'Spot count differs from receipt'
    assert all(len(v) == n for v in spots.values()), 'Incomplete map spot'
    assert all((r['block'], r['span']) == pick for r in confirm), 'Confirmation spot differs from picker'
    assert data['summary']['picked'] == list(pick) and data['summary']['gate']['passed'] == passed, 'Summary differs from recomputation'
    print('V9 page checks passed')


if __name__ == '__main__':
    main()
