import unittest
from archi_core.stacked import search, folded, verify


class Stack(unittest.TestCase):
    def solve(self, **kwargs):
        return search(
            **dict(
                dict(height=4800, bay=2655, opening=3170, soffit=4650, allow_wall=True),
                **kwargs,
            )
        )["feasible"]

    def test_pick(self):
        q = self.solve()[0]
        self.assertEqual(
            (q["flights"], q["steps"], q["rise"], q["going"]), (4, 8, 150, 260)
        )

    def test_no_extra_margin(self):
        self.assertFalse(self.solve(head=2270))

    def test_wall(self):
        self.assertFalse(self.solve(allow_wall=False))

    def test_bay(self):
        self.assertFalse(self.solve(bay=2500))

    def test_opening(self):
        self.assertFalse(self.solve(opening=3150))

    def test_two(self):
        self.assertEqual(self.solve(opening=5500)[0]["flights"], 2)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            self.solve(height=float("nan"))

    def test_profile(self):
        pts = folded(8, 260, 150, 100, 20)
        self.assertEqual(pts[0], pts[-1])

    def test_missing(self):
        with self.assertRaises(ValueError):
            verify({}, [])
