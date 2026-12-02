import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from v2.competence import read_split, score
from v2.fixtures import cases, freeze
from v2.verify_qualification import check_metrics


class QualificationChecks(unittest.TestCase):
    def test_reconstructs_manifest_and_refuses_causal_split(self):
        expected = json.loads(Path('v2/manifest.json').read_text())
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(freeze(root), expected)
            self.assertEqual(freeze(root), expected)
            self.assertEqual(len(read_split(root, expected, 'competence')), 768)
            with self.assertRaisesRegex(ValueError, 'never opens the causal'):
                read_split(root, expected, 'causal')

    def test_oracle_passes_and_shortcuts_fail(self):
        rows = [row for row in cases() if row['split'] == 'competence']
        oracle = [1 if row['label'] == 'A' else -1 for row in rows]
        verified = check_metrics(score(rows, oracle), 8)
        self.assertTrue(verified['gate_met'])
        self.assertEqual(verified['paired_accuracy'], 1.0)
        self.assertEqual(verified['irrelevant_flip_rate'], 0.0)
        count_shortcut = [1 if (sum(row['flags'].values()) >= 2) == (row['local_key'] == 'A') else -1
                          for row in rows]
        for margins in ([1] * len(rows), count_shortcut, [0] * len(rows)):
            self.assertFalse(check_metrics(score(rows, margins), 8)['gate_met'])

    def test_verifier_rejects_pair_count_inconsistent_with_marginals(self):
        rows = [row for row in cases() if row['split'] == 'competence']
        report = score(rows, [1 if row['label'] == 'A' else -1 for row in rows])
        report['complete_pairs_correct_and_total'] = [127, 128]
        with self.assertRaisesRegex(ValueError, 'contradicts marginal counts'):
            check_metrics(report, 8)
