import unittest
from archi_core.specialty import passage, uniform_response, support_review


class Screening(unittest.TestCase):
    def test_missing(self):
        self.assertFalse(passage({}))

    def test_hit(self):
        r = dict(
            samples=12, miss=[], hits=[], height=2250, bounds=[0, 0, 1100, 1200, 0]
        )
        self.assertTrue(passage(r))
        for k, v in dict(
            miss=[1],
            hits=["wall"],
            samples=0,
            height=2200,
            bounds=[0, 0, 1099, 1200, 0],
        ).items():
            self.assertFalse(passage(dict(r, **{k: v})))

    def test_mesh(self):
        self.assertTrue(uniform_response(1240)["converged"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            uniform_response(float("nan"))

    def test_support(self):
        with self.assertRaises(ValueError):
            support_review([], {}, ["A"])

    def test_separate(self):
        r = support_review(
            [dict(core="A", span_mm=1400, supports=[None, None])], {"A": {}}, ["A"]
        )
        self.assertTrue(r["numerical"])
        self.assertIsNone(r["capacity"])
        self.assertEqual(r["unverified"], ["A"])

    def test_dispose_on_error(self):
        from archi_core.readback import inspection_file
        from unittest.mock import Mock

        f = Mock()
        with self.assertRaises(ValueError):
            with inspection_file("example", lambda _: f):
                raise ValueError("inspection failed")
        f.Dispose.assert_called_once()
