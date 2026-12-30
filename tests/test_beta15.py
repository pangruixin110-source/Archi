import unittest
from archi_core.uniform import screen, verify_trial


class Uniform(unittest.TestCase):
    def solve(self, **options):
        return screen(
            **dict(
                dict(floor="1F", height=4800, opening=3169.973, boundary=3299.97),
                **options,
            )
        )

    def test_strict(self):
        p = self.solve()[0]
        self.assertFalse(p["accepted"])
        self.assertEqual(sum(p["failed"].values()), 65536)

    def test_local(self):
        p = self.solve(variants=[130, 125])
        self.assertFalse(p[1]["accepted"])
        self.assertEqual(p[2]["accepted"][0]["risers"], (8, 8, 8, 8))

    def test_floor(self):
        with self.assertRaises(ValueError):
            self.solve(floor="2F")

    def test_edge(self):
        self.assertFalse(self.solve(edge=131, variants=[125])[-1]["accepted"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.solve(variants=[0])

    def test_readback(self):
        p = dict(
            valid=True,
            solid=True,
            points=[[i, 0, 2300, 2275, 2400, 100, 4675] for i in range(351)],
            edge=[0] * 5,
        )

        def verify(r):
            return verify_trial(r, p, slab_top=4800, local_thickness=125, wall_y=130)

        self.assertTrue(verify([150] * 32))
        self.assertFalse(verify([150] * 31 + [140]))
        p["points"][150][3] = 2274
        self.assertFalse(verify([150] * 32))
        p["points"].clear()
        self.assertFalse(verify([150] * 32))

    def trial(self, row):
        points = [[i, 0, 2300, 2275, 2400, 100, 4675] for i in range(351)]
        points[0] = row
        return verify_trial(
            [150] * 32,
            dict(points=points, valid=True, solid=True, edge=[0] * 5),
            slab_top=4800,
            local_thickness=125,
            wall_y=130,
        )

    def test_inconsistent_level(self):
        self.assertFalse(self.trial([0, 0, 2300, 2275, 2450, 100, 4675]))

    def test_overstated_clearance(self):
        self.assertFalse(self.trial([0, 0, 2301, 2275, 2400, 100, 4675]))
        self.assertFalse(self.trial([0, 0, 2300, 2300, 2400, 100, 4675]))

    def test_bad_samples(self):
        for row in (None, [], [0, 0, None, 2275, 2400, 100, 4675]):
            self.assertFalse(self.trial(row))
