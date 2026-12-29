#!/usr/bin/env python3
"""Check the published page against the locked scripts and recorded runs."""
import collections
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    for line in (HERE / 'LOCKED.sha256').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        require(hashlib.sha256((HERE / name.strip()).read_bytes()).hexdigest() == digest,
                'Locked hash mismatch: ' + name)
    for script, result in [('score.py', 'result.txt'), ('recount.py', 'recount.txt')]:
        actual = subprocess.check_output([sys.executable, str(HERE / script)], cwd=HERE, text=True)
        require(actual == (HERE / result).read_text(), script + ' differs from ' + result)

    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text().splitlines()]
    page = (HERE / 'README.md').read_text()
    def contains(s):
        require(s in page, 'Page disagrees or is missing: ' + s)
    require(len(rows) == 270 and len({(r['id'], r['rep'], r['way']) for r in rows}) == 270, 'Run count')
    for label, way in [('Today', 'today'), ('Opens', 'opens'), ('Opens, thinks', 'opens, thinks')]:
        group = [r for r in rows if r['way'] == way]
        files = [r for r in group if r['id'].startswith('file-')]
        writing = [r for r in group if r['id'].startswith('write-')]
        def fraction(rs):
            return f"{sum(r['right'] for r in rs)} of {len(rs)}"
        contains(f'| {label} | {fraction(files)} | {fraction(writing)} | {fraction(group)} | {median(r["s"] for r in group):.0f} |')
    today = [r for r in rows if r['way'] == 'today' and r['id'].startswith('file-')]
    require(all(r['opened'] == 0 for r in today), 'Today opened a file')
    copied = sum('/full/path' in r['calls'][0].get('raw', '') for r in today)
    contains(f'In {copied} of {len(today)} first replies')
    thinking = [r for r in rows if r['way'] == 'opens, thinks']
    wrong = [r for r in thinking if not r['right'] and not r['up']]
    up = [r for r in thinking if r['up']]
    contains(f'{len(wrong)} of {len(thinking)} were wrong and {len(up)} were handed up')
    require(collections.Counter(r['id'].split('-')[-1] for r in wrong) == {'draft': 5, 'price': 2, 'math': 1}, 'Wrong answer categories changed')
    special = [r for r in wrong if r['id'].endswith('draft') and 'Wren' in r['answer'] and 'March\u202f3' in r['answer']]
    require(len(special) == 1, 'Special-space case changed')
    contains('One of the 8 was marked wrong')
    contains('55.6 points (35.2 to 74.1)')
    contains('31.1 points (16.7 to 46.7)')
    contains('36.1 points (11.1 to 61.1)')
    contains('It wasn\'t a broken test')
    main_part, later = page.split('## After the locked test')
    numbers = collections.Counter(re.findall(r'\d+(?:\.\d+)?', main_part))
    expected = collections.Counter({'2.5': 1, '8': 3, '30': 2, '3': 4, '270': 1, '55.6': 1, '35.2': 1, '74.1': 1, '31.1': 1, '16.7': 1, '46.7': 1, '36.1': 1, '11.1': 1, '61.1': 1, '50': 1, '15': 1, '0': 2, '54': 5, '22': 3, '36': 3, '90': 4, '52': 1, '4': 1, '45': 1, '35': 1, '80': 1, '28': 1, '43': 1, '2': 1, '202': 1, '18': 1})
    require(numbers == expected, f'Page numbers changed: {numbers - expected}; missing: {expected - numbers}')

    # The later checks, counted from their own output.
    done = [l for l in (HERE / 'confirm.txt').read_text().splitlines() if ' | ' in l]
    right = sum('| RIGHT |' in l for l in done)
    require(len(done) == 30 and not any('| handed up |' in l for l in done), 'Finished-version run changed')
    require(f'got {right} of {len(done)} jobs right' in later, 'Finished-version count')
    final = [l for l in (HERE / 'confirm_final.txt').read_text().splitlines() if ' | ' in l]
    require(len(final) == 30 and sum('| RIGHT |' in l for l in final) == 27, 'Final run count')
    handed = [l for l in final if '| handed up |' in l]
    require(len(handed) == 1 and handed[0].startswith('file-long-list |') and 'ran out of room' in handed[0], 'Final handoff')
    for lines, ids in [(done, ['file-short-draft']), (final, ['file-short-draft', 'file-long-draft'])]:
        wrong_later = [l for l in lines if '| wrong |' in l]
        require([l.split(' | ')[0] for l in wrong_later] == ids and all('Wren' not in l for l in wrong_later), 'Later wrong drafts')
    require('then 27 of 30' in later and '(confirm_final.txt)' in later, 'Final run missing from page')
    def ran_out(name):
        tries = [l for l in (HERE / name).read_text().splitlines() if ' | ' in l and 'Name a tool' not in l]
        return sum('ran out of room' in l for l in tries), len(tries), [l for l in tries if 'ran out of room' in l]
    old, n, _ = ran_out('longer_900.txt')
    new, m, which = ran_out('longer.txt')
    require(f'{old} of {n} longer writing tries' in later and f'With 2,400, {new} of {m} did' in later, 'Longer writing counts')
    require(sorted(l[2:13] for l in which) == ['Write a 300'] * 2 + ['Write a 500'] * 2, 'Which longer jobs ran out')
    waits = re.findall(r"in ([\d.]+) s \|", (HERE / 'person.txt').read_text())
    require(f'{waits[0]} and {waits[1]} seconds' in later and f'{waits[2]} seconds' in later and len(waits) == 3, 'Waiting times')
    print('Whole jobs: hashes, reports, rows and page checked')


if __name__ == '__main__':
    main()
