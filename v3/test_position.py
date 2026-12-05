import unittest

from v3.position import POSITIONS, fixtures, fixture_digest, summarize


class PositionExperimentTest(unittest.TestCase):
    def test_frozen_fixtures_are_balanced(self):
        rows = {(r["family"], r["pair"], r["local_key"], r["state"], r["panel"]): r for r in fixtures()}
        self.assertEqual(len(rows), 192)
        self.assertEqual(fixture_digest(), "3aec4a9969fb7ade16be99538081d6c4c3b1a5116d6f794339ec08e6b685e14c")
        for (family, pair, mapping, state, panel), row in rows.items():
            cross = rows[family, pair, "B" if mapping == "A" else "A", state, panel]
            self.assertEqual(row["flags"], cross["flags"])
            self.assertNotEqual(row["label"], cross["label"])

    def test_gates_distinguish_route_and_letter_controls(self):
        rows = [
            {"family": family, "pair": pair, "mapping": mapping, "state": state,
             "base": -2., "irrelevant": -2., "no_op_error": 0., "full_donor_error": 0.,
             "sites": {site: {"matched": 1., "sham": -1., "random": -2.,
                              "route_only": -2., "letter_only": 1.} for site in POSITIONS}}
            for family in range(100, 112) for pair in range(2)
            for mapping in ("A", "B") for state in ("local", "escalate")
        ]
        result = summarize(rows)["sites"]["final"]
        self.assertTrue(result["gate_met"])
        self.assertEqual(result["crossed_evidence"], "letter")
        rows[0]["no_op_error"] = .001
        self.assertFalse(summarize(rows)["sites"]["final"]["gate_met"])
        with self.assertRaises(ValueError):
            summarize(rows[1:])
