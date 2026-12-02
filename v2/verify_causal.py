"""Verify the locked V2 causal measurements without model dependencies."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from verify_receipt import average, require
from v2.causal import ADAPTER_SHA256, DIRECTIONS, MODEL, REVISION, SITES
from v2.fixtures import cases

CONDITIONS = ('base', 'patch', 'no_op', 'sham', 'random', 'irrelevant')


def verify(receipt, lock, manifest):
    require(receipt['model'] == MODEL and receipt['revision'] == lock['model_revision'] == REVISION,
            'Checkpoint mismatch')
    require(receipt['adapter_sha256'] == lock['adapter_sha256'] == ADAPTER_SHA256, 'Adapter mismatch')
    require(receipt['dtype'] == 'float32' and receipt['fixtures'] == manifest, 'Precision or fixtures changed')

    dev = sorted({row['family'] for row in cases() if row['split'] == 'dev'})
    require(lock['fit_families'] == dev[:4] and lock['select_families'] == dev[4:],
            'Development partition differs from the execution lock')
    scores = {int(site): value for site, value in lock['dev_probe_accuracy'].items()}
    require(set(scores) == set(SITES) and all(0 <= score <= 1 for score in scores.values()),
            'Invalid site-selection scores')
    site = max(SITES, key=lambda index: (scores[index], -index))
    require(receipt['site'] == lock['site'] == site, 'Selected site differs from the lock')

    expected = {(row['family'], row['pair'], row['local_key']): row['label']
                for row in cases() if row['split'] == 'causal' and row['panel'] == 'main'
                and row['state'] == 'local'}
    directions = {f'{recipient}_to_{donor}': (recipient, donor) for recipient, donor in DIRECTIONS}
    records = {}
    by_family = defaultdict(list)
    by_direction = defaultdict(list)
    for row in receipt['pair_measurements']:
        case = row['family'], row['pair'], row['local_key']
        direction = row['direction']
        key = (*case, direction)
        require(case in expected and direction in directions and key not in records,
                'Unexpected or duplicate held-out row')
        records[key] = row
        require(all(math.isfinite(row[name]) for name in CONDITIONS), 'Nonfinite margin')
        require(row['clean_correct'] is (row['base'] < 0), 'Clean decision disagrees with base margin')

        donor = row['donor']
        patched_donor = row['full_donor']
        require(donor.keys() == patched_donor.keys() == {'A', 'B'}
                and all(math.isfinite(logit) for logit in (*donor.values(), *patched_donor.values())),
                'Invalid full-donor control logits')
        error = max(abs(patched_donor[label] - donor[label]) for label in donor)
        require(math.isclose(error, row['full_donor_error'], rel_tol=0, abs_tol=1e-10),
                'Full-donor control error disagrees with its logits')

        edge = min(row['patch'] - row[name] for name in ('base', 'sham', 'random'))
        by_family[row['family']].append(edge)
        by_direction[direction].append((edge, row['clean_correct']))

    require(set(records) == {(*case, direction) for case in expected for direction in directions},
            'Held-out results are incomplete')
    for (*case, direction), row in records.items():
        recipient, donor = directions[direction]
        local = expected[tuple(case)]
        escalate = 'B' if local == 'A' else 'A'
        good, bad = (local, escalate) if donor == 'local' else (escalate, local)
        opposite = records[(*case, f'{donor}_to_{recipient}')]
        require(math.isclose(row['donor'][good] - row['donor'][bad], -opposite['base'], rel_tol=0, abs_tol=1e-10),
                'Matched donor logits disagree with the opposite clean run')

    rows = list(records.values())
    edges = {family: average(values) for family, values in by_family.items()}
    directional = {direction: {'mean_edge': average(edge for edge, _ in values),
                               'clean_accuracy': average(correct for _, correct in values)}
                   for direction, values in by_direction.items()}
    summary = {
        'cases': len(rows),
        'families': len(edges),
        'site': site,
        'mean_family_edge': average(edges.values()),
        'positive_families': sum(edge > 0 for edge in edges.values()),
        'direction_stats': directional,
        'no_op_max_error': max(abs(row['base'] - row['no_op']) for row in rows),
        'full_donor_max_error': max(row['full_donor_error'] for row in rows),
        'irrelevant_abs_shift': average(abs(row['base'] - row['irrelevant']) for row in rows),
        'irrelevant_decision_flips': sum((row['base'] > 0) != (row['irrelevant'] > 0) for row in rows),
        'decision_flips_toward_donor': sum(row['base'] < 0 < row['patch'] for row in rows),
        'decision_flips_away_from_donor': sum(row['patch'] < 0 < row['base'] for row in rows),
        'donor_decision_counts': {name: sum(row[name] > 0 for row in rows) for name in CONDITIONS},
    }
    passed = (len(edges) == 16 and summary['positive_families'] >= 12 and summary['mean_family_edge'] >= .5
              and all(value['mean_edge'] > 0 and value['clean_accuracy'] >= .75 for value in directional.values())
              and summary['no_op_max_error'] <= 1e-4
              and summary['irrelevant_decision_flips'] <= summary['decision_flips_toward_donor'] / 4)
    summary['research_gate_met'] = passed
    summary['full_donor_control_passed'] = summary['full_donor_max_error'] <= 1e-4

    reported = receipt['result']
    require(reported['research_gate_met'] is passed, 'Recomputed gate disagrees')
    for key in ('mean_family_edge', 'positive_families', 'no_op_max_error', 'full_donor_max_error',
                'irrelevant_abs_shift', 'irrelevant_decision_flips', 'decision_flips_toward_donor',
                'decision_flips_away_from_donor'):
        require(math.isclose(summary[key], reported[key], abs_tol=1e-10), f'Recomputed {key} disagrees')
    for family, edge in edges.items():
        require(math.isclose(edge, reported['family_edges'][str(family)], abs_tol=1e-10),
                f'Recomputed family edge disagrees for {family}')
    for direction, values in directional.items():
        for name, value in values.items():
            require(math.isclose(value, reported['direction_stats'][direction][name], abs_tol=1e-10),
                    f'Recomputed {direction} {name} disagrees')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    receipt = json.loads((args.output / 'intervention-receipt.json').read_text())
    lock = json.loads((args.output / 'locked-site.json').read_text())
    print(json.dumps(verify(receipt, lock, json.loads(args.manifest.read_text())), indent=2))


if __name__ == '__main__':
    main()
