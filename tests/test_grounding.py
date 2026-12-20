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

    def test_marks_absent_from_refreshed_view(self):
        for old_mark in (4, 5):
            with self.subTest(mark=old_mark), self.assertRaises(ValueError):
                self.scene["refresh"]["answer"]["mark"] = old_mark
                interpret(self.scene)

    def test_out_of_bounds_pixel(self):
        self.scene["refresh"]["marks"]["2"][0] = self.scene["refresh"]["size"][0]
        with self.assertRaises(ValueError):
            interpret(self.scene)

    def test_mismatched_hand(self):
        self.scene["refresh"]["hand"] = "right"
        with self.assertRaises(ValueError):
            interpret(self.scene)

    def test_duplicate_pair(self):
        self.scene["survey"]["answer"]["b"] = 2
        with self.assertRaises(ValueError):
            interpret(self.scene)
