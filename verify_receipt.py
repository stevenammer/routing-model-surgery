"""Independently verify a synthetic intervention receipt and print aggregate results."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from fixtures import fixtures
from intervention import MODEL, REVISION, SITES

FORWARD = 'unavailable_to_available'
REVERSE = 'available_to_unavailable'
DIRECTIONS = (FORWARD, REVERSE)
CONDITIONS = ('base', 'patch', 'no_op', 'sham', 'random', 'irrelevant')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def average(values):
    items = list(values)
    return math.fsum(items) / len(items)


def verify(receipt, manifest):
    require(receipt['model'] == MODEL and receipt['revision'] == REVISION, 'Checkpoint mismatch')
    require(receipt['site'] in SITES and receipt['dtype'] == 'float32', 'Intervention specification mismatch')
    require(receipt['fixtures'] == manifest, 'Frozen fixture manifest mismatch')
    expected = {(row['family'], row['pair'], direction)
                for row in fixtures() if row['split'] == 'heldout' for direction in DIRECTIONS}
    by_family = defaultdict(list)
    by_direction = defaultdict(list)
    records = receipt['pair_measurements']
    seen = set()
    for row in records:
        key = (row['family'], row['pair'], row['direction'])
        require(key in expected - seen, 'Unexpected or duplicate held-out result')
        seen.add(key)
        require(all(type(row[condition]) in (int, float) and math.isfinite(row[condition])
                    for condition in CONDITIONS), 'Nonfinite or invalid margin')
        require(row['clean_correct'] is (row['base'] < 0), 'Clean decision disagrees with its margin')
        effect = min(row['patch'] - row[c] for c in ('base', 'sham', 'random'))
        by_family[row['family']].append(effect)
        by_direction[row['direction']].append((effect, row['clean_correct']))
    require(seen == expected, 'Held-out results are incomplete')
    effects = [average(values) for values in by_family.values()]
    direction_summary = {direction: {'mean_edge': average(effect for effect, _ in cases),
                                     'clean_accuracy': average(correct for _, correct in cases)}
                         for direction, cases in by_direction.items()}
    summary = {
        'cases': len(records), 'families': len(effects), 'site': receipt['site'],
        'mean_family_edge': average(effects), 'positive_families': sum(effect > 0 for effect in effects),
        'direction_stats': direction_summary,
        'no_op_max_error': max(abs(row['base'] - row['no_op']) for row in records),
        'irrelevant_abs_shift': average(abs(row['base'] - row['irrelevant']) for row in records),
        'irrelevant_decision_flips': sum((row['base'] > 0) != (row['irrelevant'] > 0) for row in records),
        'decision_flips_toward_donor': sum(row['base'] < 0 < row['patch'] for row in records),
        'decision_flips_away_from_donor': sum(row['patch'] < 0 < row['base'] for row in records),
        'donor_decision_counts': {condition: sum(row[condition] > 0 for row in records)
                                  for condition in CONDITIONS},
    }
    passed = (summary['families'] == 16 and summary['positive_families'] >= 12
              and summary['mean_family_edge'] >= .5 and summary['no_op_max_error'] <= 1e-4
              and summary['irrelevant_decision_flips'] <= summary['decision_flips_toward_donor'] / 4
              and all(metrics['mean_edge'] > 0 and metrics['clean_accuracy'] >= .75
                      for metrics in direction_summary.values()))
    summary['research_gate_met'] = passed

    reported = receipt['result']
    require(reported['research_gate_met'] is passed, 'Recomputed gate disagrees with the run')
    for key in ('mean_family_edge', 'positive_families', 'no_op_max_error', 'irrelevant_abs_shift',
                'irrelevant_decision_flips', 'decision_flips_toward_donor', 'decision_flips_away_from_donor'):
        require(math.isclose(summary[key], reported[key], abs_tol=1e-10), f'Recomputed {key} disagrees')
    for direction in DIRECTIONS:
        for metric, value in direction_summary[direction].items():
            require(math.isclose(reported['direction_stats'][direction][metric], value, abs_tol=1e-10),
                    f'Recomputed {direction} {metric} disagrees')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    args = parser.parse_args()
    manifest_path = Path(__file__).with_name('fixtures-receipt.json')
    print(json.dumps(verify(json.loads(args.receipt.read_text()), json.loads(manifest_path.read_text())), indent=2))


if __name__ == '__main__':
    main()
