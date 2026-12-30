import unittest
from shapely.geometry import box
from archi_core.first_storey import convert, cut_plan


class GroundFloor(unittest.TestCase):
    def solve(self, floor="1F", original=2, **changes):
        p = dict(height=4800, bay=2655, opening=3170, soffit=4650, allow_wall=True)
        p.update(changes)
        return convert(
            floor,
            original,
            (0, 0, 2655, 3170),
            [
                box(-5000, -5000, 0, 10000),
                box(2655, -5000, 8000, 10000),
                box(0, -800, 2655, 0),
            ],
            **p,
        )

    def test_upper(self):
        for floor in ["2F", "3F", "RF"]:
            with self.assertRaises(ValueError):
                self.solve(floor)

    def test_original(self):
        with self.assertRaises(ValueError):
            self.solve(original=3)

    def test_three(self):
        result = self.solve()["three"]
        self.assertEqual(
            (result["tried"], result["min_width"], result["options"]), (192, 2960, [])
        )

    def test_fit(self):
        self.assertEqual(self.solve()["four"][0]["opening_plan"]["area"], 0)

    def test_auto_expand(self):
        self.assertEqual(
            self.solve(going_limit=265)["four"][0]["opening_plan"]["target"],
            (0, 0, 2655, 3195),
        )

    def test_protected(self):
        self.assertIsNone(cut_plan((0, 0, 1, 1), (2, 2), [box(-2, -2, 3, 3)]))

    def test_missing(self):
        with self.assertRaises(ValueError):
            cut_plan((0, 0, 1, 1), (2, 2), None)

    def test_three_larger(self):
        result = convert(
            "1F",
            2,
            (0, 0, 4000, 5600),
            [box(0, -100, 4000, 0)],
            height=4800,
            bay=4000,
            opening=5600,
            soffit=4650,
        )
        self.assertTrue(result["three"]["options"])
