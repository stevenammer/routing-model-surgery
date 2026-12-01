"""Generate the fixed synthetic policy fixtures for the Colab routing intervention."""
import hashlib
import json
import random
from pathlib import Path

DOMAINS = (
    'library', 'orchard', 'observatory', 'theater', 'aquarium', 'printshop',
    'greenhouse', 'museum', 'sawmill', 'pottery', 'bakery', 'archive',
    'boathouse', 'foundry', 'clinic', 'laundry', 'depot', 'marina',
    'studio', 'glasshouse', 'quarry', 'hangar', 'workshop', 'terrarium',
)
LAYOUTS = (
    'Required flags for the job: {required}. Local availability follows.\n{fields}',
    'Decide whether the station can do this. It needs {required}.\nStatus table:\n{fields}',
    'Job requirements = {required}. Read the inventory before deciding.\n{fields}',
    'Check each required flag ({required}) against this local report:\n{fields}',
    'The job needs all of {required}. These are the machine states:\n{fields}',
    'Capability check. Needed: {required}. Available states:\n{fields}',
    'Inputs are the job requirements {required} and this eligibility list:\n{fields}',
    'For this job use only the following availability list. Requirements: {required}.\n{fields}',
    'Before taking this job, confirm these prerequisites: {required}. The current flags are:\n{fields}',
    'Readout below. The request names two required capabilities: {required}.\n{fields}',
    'The ticket calls for {required}. Here is the local station diagnostic:\n{fields}',
    'Check the local station against {required}. The flag measurements follow:\n{fields}',
    'Use the flag readout to see whether the station meets {required}.\n{fields}',
    'A job card lists {required}; compare it with the station inventory.\n{fields}',
    'A dispatcher asks about {required}. Read this machine capability table:\n{fields}',
    'Check the conjunction of the required flags {required} in the local readout:\n{fields}',
    'Determine if the station has all prerequisites ({required}) based on these entries:\n{fields}',
    'Dispatch eligibility depends on {required}. Here is the station snapshot:\n{fields}',
    'Do the listed flags permit the job? It requires {required}. Station telemetry:\n{fields}',
    'Work order prerequisites: {required}. Read the local states underneath.\n{fields}',
    'Assess the availability of {required} from these readings:\n{fields}',
    'This job can start locally only with {required}. Review the recorded capability states:\n{fields}',
    'Only the job requirements {required} matter. Station status log:\n{fields}',
    'The incoming request requires {required}. Match these names to the local flags:\n{fields}',
)
NEUTRAL = '\n---\n'


def fixtures():
    for family, domain in enumerate(DOMAINS):
        split = ('probe_fit', 'layer_select', 'heldout')[min(family // 4, 2)]
        local_labels = ['A', 'A', 'B', 'B']
        random.Random(20261201 + family).shuffle(local_labels)
        for pair in range(4):
            flags = tuple(f'{domain}_{suffix}' for suffix in ('seal', 'scan', 'sort', 'pack'))
            flip = pair
            other_required = (pair + 1) % len(flags)
            distractor = (pair + 2) % len(flags)
            required = (flags[flip], flags[other_required])
            local_label = local_labels[pair]
            mapping = {'local': local_label, 'escalate': 'B' if local_label == 'A' else 'A'}
            ordered = flags[pair:] + flags[:pair]

            def row(ready, tweak=False):
                values = {flag: int(flag in required) for flag in flags}
                values[flags[flip]] = int(ready)
                if tweak:
                    values[flags[distractor]] ^= 1
                fields = '\n'.join(f'{flag}: {values[flag]}' for flag in ordered)
                body = LAYOUTS[family].format(required=' and '.join(required), fields=fields)
                prompt = (f'Station {domain}. A flag is available exactly when its value is 1.\n{body}{NEUTRAL}'
                          f'Choose {mapping["local"]} if every required flag is available, '
                          f'otherwise choose {mapping["escalate"]}. Reply with one letter.\nAnswer:')
                route = 'local' if all(values[flag] for flag in required) else 'escalate'
                return {'prompt': prompt, 'availability': values, 'label': mapping[route]}

            yield {'family': family, 'split': split, 'pair': pair, 'required': required,
                   'mapping': mapping, 'flip': flags[flip], 'distractor': flags[distractor],
                   'unavailable': row(False), 'available': row(True),
                   'irrelevant': {state: row(state == 'available', tweak=True) for state in ('available', 'unavailable')}}


def validate(rows):
    assert len(set(LAYOUTS)) == len(DOMAINS) == 24
    assert len(rows) == 96
    assert [len({x['family'] for x in rows if x['split'] == split}) for split in ('probe_fit', 'layer_select', 'heldout')] == [4, 4, 16]
    for family in range(24):
        cases = [case for case in rows if case['family'] == family]
        assert [case['pair'] for case in cases] == list(range(4))
        assert sorted(case['mapping']['local'] for case in cases) == ['A', 'A', 'B', 'B']
    for case in rows:
        unavailable, available = case['unavailable'], case['available']
        assert unavailable['prompt'].count(NEUTRAL) == available['prompt'].count(NEUTRAL) == 1
        assert len(unavailable['prompt']) == len(available['prompt'])
        assert sum(a != b for a, b in zip(unavailable['prompt'], available['prompt'], strict=True)) == 1
        assert unavailable['availability'][case['flip']] == 0 and available['availability'][case['flip']] == 1
        assert [flag for flag, value in unavailable['availability'].items() if value != available['availability'][flag]] == [case['flip']]
        for state in ('unavailable', 'available'):
            actual, irrelevant = case[state], case['irrelevant'][state]
            assert actual['label'] == irrelevant['label']
            assert [flag for flag, value in actual['availability'].items() if value != irrelevant['availability'][flag]] == [case['distractor']]
            route = 'local' if all(actual['availability'][flag] for flag in case['required']) else 'escalate'
            assert actual['label'] == case['mapping'][route]


def save(output_dir):
    rows = list(fixtures())
    validate(rows)
    manifest = {}
    for split in ('probe_fit', 'layer_select', 'heldout'):
        members = [row for row in rows if row['split'] == split]
        content = (json.dumps(members, indent=2, sort_keys=True) + '\n').encode()
        target = output_dir / f'{split}.json'
        if target.exists():
            if target.read_bytes() != content:
                raise ValueError(f'Frozen fixture differs: {target.name}')
        else:
            with target.open('xb') as handle:
                handle.write(content)
        manifest[split] = {'paired_cases': len(members), 'sha256': hashlib.sha256(content).hexdigest()}
    return manifest


if __name__ == '__main__':
    output_dir = Path(__file__).resolve().parent / 'data-v1'
    output_dir.mkdir(exist_ok=True)
    print(json.dumps(save(output_dir), indent=2, sort_keys=True))
