"""python -m unittest discover tests"""
import copy
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import sections
import tokens
from cadhistories import load, problems, segments


def disc(boolean, low, high, x, r):
    plane = {"origin": [0, 0, 0], "x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}
    return {"op": "extrude", "boolean": boolean, "plane": plane, "from": low, "to": high, "profiles": [[[["circle", x, 0, r]]]]}


class Designs(unittest.TestCase):
    def test_every_design_is_well_formed(self):
        ids = set()
        for d in load():
            self.assertEqual(problems(d), [], d["id"])
            self.assertNotIn(d["id"], ids)
            ids.add(d["id"])
        self.assertGreater(len(ids), 8000)

    def test_problems_are_found(self):
        good = next(load("own"))
        for break_it in (lambda d: d["steps"][0].update(boolean="cut"), lambda d: d["steps"][0]["plane"]["x"].reverse(),
                         lambda d: d["steps"][0].update({"from": 1e9}), lambda d: d.pop("license")):
            bad = copy.deepcopy(good)
            break_it(bad)
            self.assertNotEqual(problems(bad), [])

    def test_segments_join_up(self):
        loop = [["line", 0, 0], ["arc", 2, 0, 1, 0, True]]
        self.assertEqual(list(segments(loop)), [("line", (0, 0), (2, 0)), ("arc", (2, 0), (0, 0), (1, 0), True)])


class Sections(unittest.TestCase):
    def volume(self, *steps):
        return sections.volume({"steps": list(steps)})

    def test_known_volumes(self):
        self.assertAlmostEqual(self.volume(disc("join", 0, 2, 0, 3), disc("cut", 1, 5, 1, 1)), 17 * math.pi, 9)
        lens = 2 * math.acos(0.5) - math.sqrt(3) / 2
        self.assertAlmostEqual(self.volume(disc("join", 0, 1, 0, 1), disc("intersect", 0, 1, 1, 1)), lens, 9)
        self.assertAlmostEqual(self.volume(disc("join", 0, 9, 0, 1), disc("intersect", 2, 3, 0, 1)), math.pi, 9)

    def test_an_arc_that_lies_on_a_cylinder(self):
        text = "2 join 0 0 0 1 0 0 0 1 0 0 0 1 0 5 1 1 3 L 0 0 L 10 0 A 10 10 0 10 0 join 0 0 0 1 0 0 0 1 0 0 0 1 2 8 1 1 1 C 0 10 10"
        self.assertAlmostEqual(self.volume(*tokens.steps(text)), 500 - 125 * math.pi + 600 * math.pi, 8)

    def test_references(self):
        checked = 0
        for i, d in enumerate(load()):
            if i % 40 == 0 and "sections" in d["checked_by"]:
                self.assertLess(abs(sections.volume(d) / d["volume"] - 1), 1e-9, d["id"])
                checked += 1
        self.assertGreater(checked, 50)


if __name__ == "__main__":
    unittest.main()
