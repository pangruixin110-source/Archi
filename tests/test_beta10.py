import unittest
from archi_core.assurance import search
from archi_core.bay import check


class Regression(unittest.TestCase):
    def test_margin(self):
        rows = search(0, 3500, 1800, 2580, 100, 1100)
        self.assertTrue(rows and min(min(r["gaps"]) for r in rows) >= 100)

    def test_axes(self):
        for width, offset, expected in [(4000, 50, 3900), (1290, 40, 1210)]:
            self.assertEqual(
                check([12], 148, [260], [width], 4000, inset=offset)["rail_axis_width"],
                expected,
            )

    def test_evidence(self):
        from archi_core.assembly import Evidence

        e = Evidence(("a", "b"), ("L", "U"), 1, 1)
        good = dict(
            seats={"a": 1, "b": 1},
            upper={"a": [[0, 0]] * 3, "b": [[0, 0]] * 3},
            routes={"L": 1, "U": 1},
        )
        self.assertTrue(e.complete(good, [[1, 2, None]], [[1, 2, None]]))
        for field in good:
            for subset in ({}, dict(list(good[field].items())[:1])):
                self.assertFalse(
                    e.complete(
                        dict(good, **{field: subset}), [[1, 2, None]], [[1, 2, None]]
                    )
                )
        self.assertFalse(e.complete(good, [], [[1, 2, None]]))

    def test_inset(self):
        from archi_core.assembly import Flight, Stair

        s = Stair((Flight((0, 0), (1000, 0), 1290, 5, 1000, 140, 0),), (), 40, 25)
        self.assertEqual([p[0] for p in s.rail(1)], [25, 975])

    def test_dependency(self):
        from archi_core.assembly import Change

        g = Change({"T": {"L": 0, "U": 3800}}, "L", "U", 200).compile(
            {"x": {"definition": False}},
            {
                "x": dict(
                    mode="rebuild",
                    stack="T",
                    floor="L",
                    assembly="M",
                    depends=["change"],
                )
            },
        )
        self.assertEqual(g["roles"]["x"], "rebuild")
        self.assertIn("change", g["parents"]["x"])
        self.assertIn("x", g["jobs"])

    def test_whole(self):
        from archi_core.assembly import Assessment

        state = dict.fromkeys(
            ["tolerance", "walk_width", "clearance", "joints", "identity"], True
        )
        out = Assessment(state, {"complete": True}, True, True).result()
        self.assertTrue(out["eligible"])
        self.assertFalse(out["whole"])
        self.assertIn("structure", out["unknown"])

    def test_original_margin(self):
        rows = search(0, 3500, 1300, 2300, 100, 1100)
        self.assertTrue(rows and min(min(r["gaps"]) for r in rows) >= 100)

    def test_optimized(self):
        import pathlib, ast
        from archi_core import assembly

        folder = pathlib.Path(assembly.__file__).parent
        for p in folder.glob("*.py"):
            for node in ast.walk(ast.parse(p.read_text())):
                if isinstance(node, ast.Assert):
                    self.assertFalse(
                        any(
                            isinstance(n, ast.Attribute)
                            and n.attr in {"Transform", "Write", "Translate", "Mirror"}
                            for n in ast.walk(node)
                        ),
                        p,
                    )
