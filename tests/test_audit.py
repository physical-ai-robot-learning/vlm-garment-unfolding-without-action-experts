import unittest
from audit import EVENTS, analyze, approval_gaps, audit


class AuditTests(unittest.TestCase):
    def test_totals(self):
        totals = audit()
        self.assertEqual(sum(v["chain_runs"] for v in totals["dates"].values()), 16)
        self.assertEqual(totals["planner_events"]["invalid"], 59)
        self.assertEqual(totals["qualifying_releases"], 26)
        self.assertEqual(totals["approval_gap_rows"], {"min": 9, "median": 16, "max": 77})

    def test_latest_pair_preceding_lift(self):
        s = dict(ok_left=[1, 4, 10], ok_right=[3], lift=[5, 6], lay=[6], back=[7], release=[8])
        self.assertEqual(list(approval_gaps(s)), [1])
        s["ok_right"] = [4]
        self.assertEqual(list(approval_gaps(s)), [0])
        s["ok_right"] = [6]
        self.assertEqual(list(approval_gaps(s)), [])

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
