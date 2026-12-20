import unittest
from audit import EVENTS, analyze, audit


class AuditTests(unittest.TestCase):
    def test_totals(self):
        totals = audit()
        self.assertEqual(sum(v["chain_runs"] for v in totals["dates"].values()), 16)
        self.assertEqual(totals["planner_events"]["invalid"], 59)

    def test_separate_rounds(self):
        case = dict.fromkeys(EVENTS, "")
        case.update(case="demo", cycles="10", ok_left="1", ok_right="3", lift="4",
                    lay="4", back="6", release="8 9", round="2")
        self.assertEqual(analyze(case)["both_same_round_runs"], 0)
        case["round"] = "4"
        self.assertEqual(analyze(case)["both_same_round_runs"], 1)
        self.assertEqual(analyze(case)["chain_runs"], 0)
        case["round"] = ""
        self.assertEqual(analyze(case)["chain_runs"], 1)
        self.assertEqual(analyze(case)["release_events"], 2)
