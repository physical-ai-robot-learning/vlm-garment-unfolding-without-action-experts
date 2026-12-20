import json
import unittest
from grounding import DATA, interpret


class GroundingTests(unittest.TestCase):
    def setUp(self):
        self.scene = json.loads(DATA.read_text())

    def test_same_number_different_views(self):
        report = interpret(self.scene)
        self.assertEqual(report["first_hand"], "right")
        self.assertEqual(report["second_hand"], "left")
        self.assertEqual(report["initial_pair"][0]["pixel"], [327, 645])
        self.assertEqual(report["updated_target"]["pixel"], [260, 631])

    def test_review_is_local_and_does_not_rewrite_evidence(self):
        edited = interpret(self.scene, 3)
        self.assertEqual(edited["source"], "offline human edit")
        self.assertEqual(edited["updated_target"]["mark"], 3)
        self.assertEqual(interpret(self.scene)["updated_target"]["mark"], 2)
        for old_mark in (4, 5):
            with self.assertRaises(ValueError):
                interpret(self.scene, old_mark)

    def test_mismatched_hand_and_duplicate_pair(self):
        self.scene["refresh"]["hand"] = "right"
        with self.assertRaises(ValueError):
            interpret(self.scene)
        self.scene["refresh"]["hand"] = "left"
        self.scene["survey"]["answer"]["b"] = 2
        with self.assertRaises(ValueError):
            interpret(self.scene)
