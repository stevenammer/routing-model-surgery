#!/usr/bin/env python3
"""Check the published numeric claims against the saved results and rows."""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def require(condition, message):
    if not condition:
        raise SystemExit('FAIL: ' + message)

part1, part2, part3 = ((HERE / f'part{i}.txt').read_text() for i in (1, 2, 3))
for source, fragments in [
    (part1, ['820 questions, 270 papers', 'all of it  29.4%', 'all of it  61.0%', '316; the other way: 57; gain +31.6%', '+27.2% to +35.9%']),
    (part2, ['820 questions with an answer, 58 without', 'score  26.1', 'score  41.2', '+15.1 points (+12.5 to +17.8)', 'score   8.3', 'score   9.6', '+1.3 points (-0.0 to +2.5)', 'making things up +3.4 points (-5.5 to +13.3)']),
    (part3, ['worker find   score  39.6', 'worker today  score  28.9', '+10.6 (+8.3 to +13.0)', 'worker find   score  14.6', 'worker today  score   8.7', '+5.9 (+4.5 to +7.4)', 'think  find   score  27.1', 'think  today  score  19.3', '+7.8 (+5.5 to +10.1)', '+12.4 (+10.3 to +14.6)', 'think  find   score   2.8', 'worker exact  score  52.0', 'wrote 180 tokens', 'wrote 525 tokens'])
]:
    for fragment in fragments:
        require(fragment in source, 'source changed or missing: ' + fragment)

picked = json.loads((HERE / 'rows/picked.json').read_text())
require([round(picked['scores'][k], 1) for k in ('worker', 'noact', 'last', 'bare', 'think')] == [11.1, 10.9, 19.4, 15.8, 23.4] and picked['winner'] == 'think', 'practice scores')
rows = [json.loads(line) for line in (HERE / 'rows/test-qwen35-4b.jsonl').read_text().splitlines()]
find = [r for r in rows if r['way'] == 'think' and r['view'] == 'find']
require(len(find) == 820 and round(100 * sum(r['wrote'] >= 899 for r in find) / len(find)) == 96, 'Qwen token-limit count')

# Recount the independent part 4 rows and compare the saved output.
recount = subprocess.check_output([sys.executable, str(HERE / 'recount4.py')], text=True)
require(recount == (HERE / 'recount4.txt').read_text(), 'part 4 recount differs')
p4 = (HERE / 'part4.txt').read_text()
for fragment in ('13.4', '25.1', '+11.7 points (+9.7 to +13.8)', 'first step right 79 of 300', 'first step right 16 of 300', '1. Thinking helps the answer: YES', '2. The first step is safe: NO'):
    require(fragment in p4, 'part 4 source: ' + fragment)
for fragment in ("'answered without the file': 165", "'copied the example path': 56", "'nothing usable': 140", "'answered without the file': 104", "'copied the example path': 29", "'asked for something else': 11", 'hit the limit 39 tokens 179', 'hit the limit 152 tokens 667'):
    require(fragment in recount, 'part 4 recount: ' + fragment)

# Check every number in the page, including labels and link text. Links' destinations
# are excluded because they contain filenames and publication identifiers, not claims.
page = re.sub(r'\]\([^)]*\)', ']', (HERE / 'README.md').read_text())
numbers = re.findall(r'(?<![\d.])[+-]?\d+(?:[,.]\d+)*', page)
EXPECTED = ['6,000', '1,500', '820', '270', '29.4', '61.0', '31.6', '27.2', '35.9', '57', '316', '4', '1', '2.5', '13.4', '25.1', '11.7', '9.7', '13.8', '10', '2', '16', '300', '79', '79', '300', '26', '165', '56', '140', '104', '29', '11', '667', '179', '152', '820', '900', '39', '4', '4', '100', '3.5', '4', '2', '26.1', '41.2', '+15.1', '12.5', '17.8', '3.5', '4', '3', '28.9', '39.6', '+10.6', '8.3', '13.0', '2.5', '8', '2', '8.3', '9.6', '+1.3', '-0.0', '2.5', '2.5', '8', '3', '8.7', '14.6', '+5.9', '4.5', '7.4', '2.5', '8', '3', '19.3', '27.1', '+7.8', '5.5', '10.1', '2', '3', '1', '12.4', '10.3', '14.6', '39.6', '2.8', '900', '96', '899', '3', '2', '2', '11.1', '10.9', '19.4', '15.8', '23.4', '180', '525', '12', '20', '35', '3', '39.6', '52.0', '58', '2', '+3.4', '-5.5', '+13.3', '3', '3', '2', '2', '3', '1', '2', '3', '3']
require(numbers == EXPECTED, 'page numbers changed; verify each claim and update the checker')
print('PASS: page numbers match the saved results and row counts')
