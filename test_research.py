from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fixtures import fixtures, save
from intervention import MODEL, REVISION, family_receipt, load_frozen
from verify_receipt import DIRECTIONS, verify


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def project(u, x):
    coefficient = dot(u, x)
    return tuple(a - coefficient * b for a, b in zip(x, u, strict=True))


class ResearchChecks(unittest.TestCase):
    def test_frozen_fixtures_and_hashes(self):
        expected = json.loads(Path(__file__).with_name('fixtures-receipt.json').read_text())
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(save(root), expected)
            self.assertEqual(save(root), expected)
            self.assertEqual(len(load_frozen(root / 'heldout.json', expected['heldout'])), 64)
            with (root / 'heldout.json').open('a') as handle:
                handle.write(' ')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                load_frozen(root / 'heldout.json', expected['heldout'])

    def test_exact_projection(self):
        directions = ((0, 1), (1, 0), (Fraction(3, 5), Fraction(4, 5)), (Fraction(-4, 5), Fraction(3, 5)))
        for u, x in product(directions, product(range(-4, 5), repeat=2)):
            v = (-u[1], u[0])
            result = project(u, x)
            self.assertEqual(dot(u, u), 1)
            self.assertEqual(dot(u, result), 0)
            self.assertEqual(dot(v, result), dot(v, x))
            self.assertEqual(project(u, result), result)

    def test_research_gate_requires_effect_and_controls(self):
        rows = [{'family': i, 'direction': direction, 'clean_correct': True, 'base': -1,
                 'patch': 1, 'sham': -1, 'random': -1, 'no_op': -1, 'irrelevant': -1}
                for i in range(16) for direction in ('up', 'down')]
        self.assertTrue(family_receipt(rows)['research_gate_met'])
        for key, bad in [('patch', -1), ('clean_correct', False), ('no_op', -.5), ('irrelevant', 1)]:
            with self.subTest(control=key):
                changed = [dict(row, **{key: bad}) for row in rows]
                self.assertFalse(family_receipt(changed)['research_gate_met'])

    def test_receipt_rejects_incomplete_or_altered_measurements(self):
        manifest = json.loads(Path(__file__).with_name('fixtures-receipt.json').read_text())
        rows = [{'family': item['family'], 'pair': item['pair'], 'direction': direction,
                 'clean_correct': True, 'base': -1, 'patch': 1, 'sham': -1, 'random': -1,
                 'no_op': -1, 'irrelevant': -1}
                for item in fixtures() if item['split'] == 'heldout' for direction in DIRECTIONS]
        receipt = {'model': MODEL, 'revision': REVISION, 'site': 5, 'dtype': 'float32',
                   'fixtures': manifest, 'pair_measurements': rows, 'result': family_receipt(rows)}
        self.assertEqual(verify(receipt, manifest)['decision_flips_toward_donor'], 128)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            verify(dict(receipt, pair_measurements=rows[1:]), manifest)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            verify(dict(receipt, pair_measurements=rows + rows[:1]), manifest)
        with self.assertRaisesRegex(ValueError, 'disagrees'):
            verify(dict(receipt, result=dict(receipt['result'], positive_families=1)), manifest)
