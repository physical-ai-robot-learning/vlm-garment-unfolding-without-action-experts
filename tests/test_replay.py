import unittest
from replay import Observation, intent, metrics, read, replay


class ReplayTests(unittest.TestCase):
    def test_wrist_denominator(self):
        w = metrics()["wrist"]
        self.assertEqual((w["total"], w["scored"], w["uncertain"]), (96, 61, 35))
        self.assertAlmostEqual(w["accuracy"], 59/61)
        self.assertAlmostEqual(w["recall"], 25/27)

    def test_units(self):
        a = metrics()["archive"]
        self.assertEqual((a["accepted"], a["release_runs"], a["release_events"]), (65, 18, 29))
        self.assertEqual((a["chain_runs"], a["cycles"]), (16, 5253))

    def test_asymmetric_grasps(self):
        for held, free in [("left", "right"), ("right", "left")]:
            o = Observation(**{held:"holding", free:"empty"}, phase="acquire", age=.2)
            self.assertEqual(intent(o), f"retain {held} and locate {free}")

    def test_loss_and_stale_views(self):
        self.assertEqual(intent(Observation("empty", "holding", "raised", .1)), "review possible slip")
        for age in (float("nan"), -1, 3):
            self.assertEqual(intent(Observation("holding", "holding", "supported", age)), "request a fresh view")
        self.assertEqual(intent(Observation("unclear", "holding", "acquire", .5)), "request a fresh view")

    def test_operator_and_time_filter(self):
        normal, reviewed = list(replay()), list(replay(review_at=20))
        self.assertEqual(len(normal), 6)
        self.assertEqual([r["recorded"] for r in normal], [r["recorded"] for r in reviewed])
        self.assertEqual(reviewed[3]["reference_intent"], "pause for review")
        self.assertTrue(all(x["reference_intent"] == "request a fresh view" for x in replay(1)))

    def test_context_reverses_decision(self):
        self.assertNotEqual(intent(Observation("holding", "holding", "raised", .1)),
                            intent(Observation("holding", "holding", "supported", .1)))
        self.assertEqual(read("example")[-1]["context"], "released")


if __name__ == "__main__":
    unittest.main()
