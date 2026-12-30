"""Counts flips straight from the saved rows, without the scorer. Flip: right (below 0) before the edit, wrong (above 0) after."""
import json
from pathlib import Path
D=Path(__file__).resolve().parent; before=after=0
print('| Copy | Set | Letter flips at 14 / 15 / 16 / 17 / 18 / 19 / 22 | Decision flips at 12 / 13 / 14 / 15 | Letter onset |\n| --- | --- | --- | --- | ---: |')
for s in range(11,15):
    for k in ('same','early','mlp'):
        for p in 'AB':
            f=D/f'{k}-{s}'/f'panel-{p}.json'
            if not f.exists(): continue
            L=[0]*24; R=[0]*24
            for r in json.loads(f.read_text())['rows']:
                if r['base']<0: L[r['block']]+=r['arms']['letter']>0; R[r['block']]+=r['arms']['route']>0
            before+=sum(L[:15]); after+=sum(R[15:]); on=next((b for b in range(23) if L[b]>=12 and L[b+1]>=12),None)
            print(f"| {k}-{s} | {p} | {' / '.join(str(L[b]) for b in (14,15,16,17,18,19,22))} | {' / '.join(str(R[b]) for b in (12,13,14,15))} | {on} |")
print(f'\nAcross all of these, letter flips before block 15: {before}. Decision flips at block 15 or later: {after}.')
