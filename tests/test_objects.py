import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from shapely.geometry import box

from archi_core.cad import CADReader, Overlay
from archi_core.example import main
from archi_core.io3dm import ModelBuilder, ModelChecker
from archi_core.kernel import load
from archi_core.model import (
    Ceiling,
    Door,
    DormUnit,
    Group,
    Railing,
    Slab,
    Stair,
    Storey,
    Wall,
    Window,
)


class Checks(unittest.TestCase):
    def setUp(self):
        self.wall = Wall(
            "w",
            Storey("L2", 4000, 8000),
            6000,
            200,
            [Door("D", 100, 900, 2200), Window("W", 1200, 1800, 900, 600)],
        )

    def test_wall(self):
        a = self.wall
        b = a.revise("W", sill=1100)
        self.assertEqual(a.plan()["expected_volume"], 3900000000 - 900 * 2200 * 200)
        self.assertEqual(
            b.plan()["expected_volume"] - a.plan()["expected_volume"], 72000000
        )
        self.assertEqual(a.openings[1].sill, 900)
        self.assertEqual(b.openings[1].limits(b.storey), (5100, 7400))

    def test_collisions(self):
        for changes in [{"left": 500}, {"left": 5800}, {"sill": 3500}]:
            with self.assertRaises(ValueError):
                self.wall.revise("W", **changes)
        with self.assertRaises(ValueError):
            Group("L", [self.wall, self.wall])

    def test_stair(self):
        stair = Stair("S", 0, (150, 150, 200), 300, 1200)
        self.assertEqual(Railing(stair, 900).rail_path()[-1], (600, 0, 1400))
        self.assertEqual(sum(p.volume for p in stair.parts()), 950 * 300 * 1200)

    def test_mirror(self):
        unit = DormUnit("A", (Slab.at("s", box(0, 0, 4, 3), 0, 1),))
        self.assertEqual(unit.place("2", 8, 0, True)[0].footprint.bounds, (4, 0, 8, 3))

    def test_ceiling(self):
        c = Ceiling(
            "C",
            (
                (
                    (0, 0, 2900),
                    (3000, 0, 2900),
                    (3000, 3000, 2900),
                    (0, 3000, 2900),
                    (0, 0, 2900),
                ),
            ),
        )
        self.assertEqual(
            c.plan(width=20, height=30, gap=150, trim_width=35, trim_height=20)[
                "verification"
            ]["outside_area"],
            0,
        )

    def test_materials(self):
        regions = {
            "wall": box(0, 0, 100, 100),
            "door": box(100, 0, 200, 100),
            "window": box(200, 0, 300, 100),
        }
        _, audit, _ = CADReader.preprocess(regions, (0, 0), (5, 5, 0.05))
        self.assertEqual(audit["partition_gap_area_mm2"], 0)

    def test_overlay(self):
        row = {"id": "a", "role": "wall", "points": [[0, 0], [10, 0]]}
        self.assertTrue(Overlay(0.1).compare([row], [])["missing"])

    def test_window_modes(self):
        m = load("window_levels")
        rows = [{"base": 0, "upper": 4000, "mode": "fixed-size", "height": 1200}]
        self.assertEqual(
            m.WindowRule(800, 600).calculate(rows), m.calculate(rows, 800, 600)
        )

    def test_hole_shift(self):
        slab = Slab.at("s", box(0, 0, 10, 10), 0, 2)
        a, b = [slab.cut(box(i, 1, i + 1, 2)) for i in (1, 5)]
        result = ModelChecker.compare({"s": a}, {"s": b})["changed"]["s"]
        self.assertEqual(result["area_delta_mm2"], 0)
        self.assertEqual(result["difference_mm2"], 2)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample"
            report = main(path)
            self.assertEqual(
                sum(p["volume_delta_mm3"] for p in report["changed"].values()), 72000000
            )
            saved = ModelBuilder.read(path / "after.3dm")
            self.assertEqual(len(saved["demo/B1/L1/S01"].footprint.interiors), 1)
            with self.assertRaises(FileExistsError):
                main(path)


class ReaderTests(unittest.TestCase):
    def test_placed_ring(self):
        row = {
            "type": "LWPOLYLINE",
            "handle": "p",
            "layer": "sample",
            "flag": 512,
            "extrusionDirection": {"x": 0, "y": 0, "z": 1},
            "vertices": [{"x": x, "y": y} for x, y in [(0, 0), (2, 0), (2, 2), (0, 2)]],
        }
        ref = {
            "type": "INSERT",
            "handle": "i",
            "rotation": 0,
            "name": "b",
            "xScale": 1,
            "yScale": 1,
            "rowCount": 1,
            "columnCount": 1,
            "insertionPoint": {"x": 7, "y": 2},
            "extrusionDirection": {"x": 0, "y": 0, "z": 1},
        }
        block = {"name": "b", "basePoint": {"x": 1, "y": 1}, "entities": [row]}
        data = {
            "header": {"INSUNITS": 6},
            "entities": [ref],
            "tables": {"BLOCK_RECORD": {"entries": [block]}},
        }
        reader = CADReader(data, 1000)
        self.assertEqual(reader.ring("i/p", (5, 0)).bounds, (1000, 1000, 3000, 3000))
        ref["rotation"] = 1
        with self.assertRaises(ValueError):
            CADReader(data, 1000)

    def test_reject_scope_change(self):
        p = Slab.at("s", box(1, 1, 5, 5), 0, 1)
        d = ModelChecker.compare({"s": p}, {"t": replace(p, key="t")})
        self.assertEqual(d["missing"], ["s"])
        self.assertEqual(d["extra"], ["t"])
