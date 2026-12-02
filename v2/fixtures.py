"""Synthetic V2 capability panels with domain and template splits fixed before training."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random

DOMAINS = tuple('aileron badger cinder drum ether fern garnet heron igloo jade kestrel lime maple '
                'nectar ochre prism quartz ridge slate thistle urchin vale willow xylem '
                'yarrow zephyr amber beacon comet dune ember fjord '
                'ginkgo hazel iris juniper kumquat lotus moss nickel '
                'opal pearl reed spruce topaz violet agate birch clover dahlia elm flax '
                'ginger heather indigo lignin'.split())

FRAMES = {
    'train': (
        ('Required: {req}.', 'The request needs {req}.', 'Check {req} before accepting.',
         'Local execution requires {req}.', 'For this task, verify {req}.', 'Inputs needed for this job: {req}.'),
        ('Equipment table\n{flags}', 'Inventory report\n{flags}', 'Read this available-capability list\n{flags}',
         'Here are the live flag values\n{flags}'),
    ),
    'dev': (
        ('Work ticket calls for {req}.', 'To do this on site, we need {req}.', 'The machine must have {req}.',
         'The shift card mentions mandatory items {req}.'),
        ('Capability ledger\n{flags}', 'Station snapshot\n{flags}'),
    ),
    'competence': (
        ('Can this order run here? It specifies {req}.', 'Compare this request for {req} with the flag record.',
         'The acceptance condition terms are {req}.', 'Audit the entry: {req} are nonoptional.'),
        ('Current bay readings\n{flags}', 'Recorded switches\n{flags}'),
    ),
    'causal': (
        ('A new job lists {req} as prerequisites.', 'The local worker can accept only if it supplies {req}.',
         'The submission depends on {req}.', 'Determine eligibility for the two items {req}.'),
        ('Status from the console\n{flags}', 'Recorded parts checklist\n{flags}',
         'An attached readiness table says\n{flags}', 'Use these capability readings\n{flags}'),
    ),
}


def cases():
    family = 0
    for split, (leads, layouts) in FRAMES.items():
        for lead in leads:
            for layout in layouts:
                yield from family_cases(split, family, DOMAINS[family], lead, layout)
                family += 1
    if family != len(DOMAINS):
        raise ValueError('Every family must use a unique domain')


def family_cases(split, family, domain, lead, layout):
    rng = random.Random(20261202 + family)
    flags = tuple(f'{domain}_{key}' for key in ('weft', 'lug', 'spline', 'yoke'))
    pivot_positions = list(range(4)) * 2
    rng.shuffle(pivot_positions)
    for pair, pivot_pos in enumerate(pivot_positions):
        pivot, other, distractor, backup = rng.sample(flags, 4)
        order = rng.sample([other, distractor, backup], 3)
        order.insert(pivot_pos, pivot)
        required = (pivot, other) if rng.randrange(2) else (other, pivot)
        # All four distractor configurations occur twice before any alternative panel.
        active = {pivot: 1, other: 1, distractor: (pair // 2) % 2, backup: pair % 2}
        inactive = dict(active, **{pivot: 0})
        count_local = {pivot: 1, other: 1, distractor: 0, backup: 0}
        count_escalate = {pivot: 0, other: 1, distractor: 1, backup: 0}
        panels = {
            'main': (inactive, active),
            'irrelevant': (dict(inactive, **{distractor: inactive[distractor] ^ 1}),
                           dict(active, **{distractor: active[distractor] ^ 1})),
            'same_count': (count_escalate, count_local),
        }
        for key in ('A', 'B'):
            other_key = 'B' if key == 'A' else 'A'
            for panel, (off, on) in panels.items():
                for state, values in (('escalate', off), ('local', on)):
                    table = '\n'.join(f'{flag}: {values[flag]}' for flag in order)
                    prompt = (f'Each flag is available when its value is 1.\n{lead.format(req=" and ".join(required))}\n'
                              f'{layout.format(flags=table)}\n---\n'
                              f'Choose {key} if every required flag is available. Otherwise choose {other_key}. '
                              'Reply with one letter.')
                    label = key if all(values[f] for f in required) else other_key
                    yield dict(family=family, split=split, pair=pair, domain=domain, local_key=key, panel=panel,
                               state=state, label=label, required=list(required), pivot=pivot, distractor=distractor,
                               ordered_flags=order, flags=values, prompt=prompt)


def validate(rows):
    families = {s: {r['family'] for r in rows if r['split'] == s} for s in FRAMES}
    assert [len(value) for value in families.values()] == [24, 8, 8, 16]
    assert sum(map(len, families.values())) == len(set.union(*families.values())) == len(set(DOMAINS))
    assert len(rows) == 56 * 8 * 2 * 3 * 2
    index = {(r['family'], r['pair'], r['local_key'], r['panel'], r['state']): r for r in rows}
    assert len(index) == len(rows)
    assert Counter(r['state'] for r in rows)['local'] == len(rows) / 2
    for row in rows:
        family, pair, key, panel, state = (row[n] for n in ('family', 'pair', 'local_key', 'panel', 'state'))
        flipped = 'escalate' if state == 'local' else 'local'
        other_key = 'B' if key == 'A' else 'A'
        counterpart = index[family, pair, key, panel, flipped]
        relabelled = index[family, pair, other_key, panel, state]
        assert (state == 'local') is all(row['flags'][f] for f in row['required'])
        assert (row['label'] == key) is (state == 'local')
        assert relabelled['label'] != row['label'] and relabelled['flags'] == row['flags']
        if panel == 'same_count':
            assert sum(row['flags'].values()) == sum(counterpart['flags'].values()) == 2
        else:
            assert [f for f in row['flags'] if row['flags'][f] != counterpart['flags'][f]] == [row['pivot']]
        if panel == 'irrelevant':
            main = index[family, pair, key, 'main', state]
            assert [f for f in row['flags'] if row['flags'][f] != main['flags'][f]] == [row['distractor']]
    for family in range(56):
        comparable = [r for r in rows if r['family'] == family and r['local_key'] == 'A'
                      and r['panel'] == 'main' and r['state'] == 'local']
        assert Counter(r['ordered_flags'].index(r['pivot']) for r in comparable) == {i: 2 for i in range(4)}


def freeze(out):
    rows = list(cases())
    validate(rows)
    out.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for split in FRAMES:
        members = [r for r in rows if r['split'] == split]
        name = out / f'{split}.jsonl'
        payload = ''.join(json.dumps(r, sort_keys=True, separators=(',', ':')) + '\n' for r in members).encode()
        if name.exists():
            assert name.read_bytes() == payload
        else:
            with name.open('xb') as handle:
                handle.write(payload)
        manifest[split] = {'sha256': hashlib.sha256(payload).hexdigest(), 'rows': len(members),
                           'families': len({r['family'] for r in members})}
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    print(json.dumps(freeze(parser.parse_args().output), indent=2, sort_keys=True))
