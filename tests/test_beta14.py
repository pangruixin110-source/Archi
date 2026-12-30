import unittest
from shapely.geometry import box
from archi_core.balance import balance
from archi_core.stacked import folded, verify


class Clearance(unittest.TestCase):
    def solve(self, **options):
        data = dict(
            floor="1F",
            rect=(0, 0, 2655, 3169.973),
            barriers=[box(0, -400, 2655, 0), box(0, 3299.97, 2655, 4000)],
            height=4800,
            soffit=4650,
            plate=100,
            going=260,
        )
        return balance(**dict(data, **options))

    def test_maximin(self):
        cases = self.solve()
        self.assertEqual(len(cases), 11)
        self.assertEqual(cases[0]["margin"], 25)
        self.assertEqual(cases[0]["levels"][2], 2375)

    def test_baseline(self):
        row = self.solve()[0]
        self.assertEqual(sum(n * h for n, h in zip(row["risers"], row["rises"])), 4800)
        self.assertEqual(row["risers"], [8, 8, 8, 9])

    def test_reserve(self):
        with self.assertRaises(ValueError):
            self.solve(minimum_reserve=26)

    def test_protected(self):
        with self.assertRaises(ValueError):
            self.solve(barriers=[box(-500, -500, 4500, 4500)])

    def test_upper(self):
        with self.assertRaises(ValueError):
            self.solve(floor="2F")

    def test_plate(self):
        with self.assertRaises(ValueError):
            self.solve(plate=130)

    def test_web(self):
        with self.assertRaises(ValueError):
            folded(8, 260, 150, 100, 8, web=20)

    def test_floor(self):
        with self.assertRaises(ValueError):
            self.solve(soffit=4600)
