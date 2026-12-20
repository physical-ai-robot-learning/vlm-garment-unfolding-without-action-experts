import unittest
from audit import EVENTS, analyze, approval_gaps, audit, metrics, read


class AuditTests(unittest.TestCase):
    def test_wrist_denominator(self):
        w = metrics()["wrist"]
        self.assertEqual((w["total"], w["scored"], w["uncertain"]), (96, 61, 35))
        self.assertAlmostEqual(w["accuracy"], 59/61)
        self.assertAlmostEqual(w["recall"], 25/27)

    def test_units(self):
        a = metrics()["archive"]
        self.assertEqual((a["accepted"], a["release_runs"], a["release_events"]), (65, 18, 29))
        self.assertEqual((a["chain_runs"], a["cycles"]), (16, 5253))

    def test_r52_event_times(self):
        points = {int(r["log_index"]): r for r in read("example")}
        self.assertEqual(sorted(points), [0, 7, 16, 20, 29, 32])
        self.assertAlmostEqual(float(points[16]["relative_s"]) - float(points[7]["relative_s"]), 19.923)
        self.assertEqual(points[20]["event"], "Lift complete")
        self.assertAlmostEqual(float(points[20]["evidence_age_s"]), 1.650)

    def test_uncertain_wrist_predictions(self):
        threshold = float(read("scoring")[0]["threshold"])
        held = [r for r in read("observations") if float(r["score"]) >= threshold]
        self.assertEqual(len(held), 38)
        self.assertEqual(sum(r["reference"] == "uncertain" for r in held), 13)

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
