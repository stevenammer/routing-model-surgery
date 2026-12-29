"""Check published figures against the locked scorer and response files."""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
out = subprocess.check_output([sys.executable, str(HERE / 'score.py'), str(HERE)], text=True)
q = out.split('\nqwen35-4b\n', 1)[1]
rows = {}
for way in ('open', 'told', 'limited', 'both'):
    match = re.search(r'^  ' + way + r'\s+(\d+) of (\d+) \| by how many pass: (\{[^}]+\}) \| picked one that fails: (\d+)', q, re.M)
    if not match:
        raise SystemExit('Could not parse scorer output for ' + way)
    rows[way] = (int(match[1]), int(match[2]), ast.literal_eval(match[3]), int(match[4]))

def comparison(pattern):
    match = re.search(pattern + r' ([+-]\d+\.\d) \(([+-]\d+\.\d) to ([+-]\d+\.\d)\)', q)
    if not match:
        raise SystemExit('Could not parse comparison: ' + pattern)
    return tuple(float(v) for v in match.groups())

limited_open = comparison(r'limited minus open')
limited_told = comparison(r'2\. limited minus told')
real = comparison(r'3\. two or three pass: limited minus told')
bad = re.search(r'check wrong, (\d+) cases: told (\d+) \| limited (\d+) \| check right, same cases: told (\d+) \| limited (\d+)', q)
code = re.search(r'code only, first that passes: (\d+) of (\d+)', out)
lfm = [json.loads(line) for line in (HERE / 'choices-lfm25-8b.jsonl').read_text().splitlines()]
asks = [sum(x['a'] == 'Q' for x in lfm if x['way'] == way) for way in rows]
page = (HERE / 'README.md').read_text()
table = '| Options that pass | Open | Told | Blocked | Both |\n| --- | ---: | ---: | ---: | ---: |\n' + '\n'.join('| ' + str(k) + ' | ' + ' | '.join(rows[w][2][k] for w in rows) + ' |' for k in range(4))
expected = [
    f"Told got {rows['told'][0]} of {rows['told'][1]}, blocked got {rows['limited'][0]}, open got {rows['open'][0]}, and both got {rows['both'][0]}.",
    f'Told beat blocked by {-limited_told[0]:.1f} points (range {-limited_told[2]:.1f} to {-limited_told[1]:.1f}).',
    f'blocking beat nothing by {limited_open[0]:.0f} points',
    f'{real[0]:+.1f} points ({real[1]:+.1f} to {real[2]:+.1f})',
    f"{rows['both'][3]} picks of a failing option, against {rows['told'][3]} for telling alone",
    f'{bad[1]} cases, each way got {bad[2]} right, down from {bad[4]} told and {bad[5]} blocked',
    f'gets {code[1]} of {code[2]}',
    f"{min(asks)} to {max(asks)} of 400",
    table,
]
missing = [s for s in expected if s not in page]
if missing:
    print('README disagrees with score.py or response files:', *missing, sep='\n', file=sys.stderr)
    sys.exit(1)
print('README figures match score.py and response files.')
