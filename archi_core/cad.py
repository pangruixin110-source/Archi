"""Subset of LibreDWG Web JSON: registered straight/bulged XY polylines.
Translation-only single inserts. Flags and caller-approved implicit closures logged.
"""

from math import atan, atan2, ceil, cos, hypot, sin, sqrt

from shapely.geometry import Polygon

from .kernel import load
from .model import positive, require


class CADReader:
    def __init__(self, data, mm_per_unit):
        positive(mm_per_unit)
        self.factor = mm_per_unit
        self.units = data["header"].get("INSUNITS")
        self.index = {}
        self.log = []
        blocks = {b["name"]: b for b in data["tables"]["BLOCK_RECORD"]["entries"]}

        def walk(rows, x, y, path):
            for row in rows:
                key = "/".join(path + [row["handle"]])
                if row["type"] == "INSERT":
                    require(
                        len(path) < 24
                        and row["rotation"] == 0
                        and row["xScale"] == row["yScale"] == 1
                        and row["rowCount"] == row["columnCount"] == 1
                        and row["extrusionDirection"] == {"x": 0, "y": 0, "z": 1},
                        "unsupported block transform " + key,
                    )
                    block = blocks[row["name"]]
                    ip, bp = row["insertionPoint"], block["basePoint"]
                    walk(
                        block["entities"],
                        x + ip["x"] - bp["x"],
                        y + ip["y"] - bp["y"],
                        path + [row["handle"]],
                    )
                elif row["type"] == "LWPOLYLINE":
                    require(key not in self.index, "duplicate CAD path")
                    self.index[key] = (row, x, y)

        walk(data["entities"], 0, 0, [])

    def ring(self, key, origin=(0, 0), sag_mm=0.005, close=False):
        positive(sag_mm)
        row, x, y = self.index[key]
        require(
            row["extrusionDirection"]
            in ({"x": 0, "y": 0, "z": 1}, {"x": 0, "y": 0, "z": 0}),
            "non-XY normal",
        )
        vs = row["vertices"]
        closed = bool(row["flag"] & 512) or vs[0] == vs[-1]
        require(closed or close, "implicit closure requires review " + key)
        pts = [
            (
                (v["x"] + x - origin[0]) * self.factor,
                (v["y"] + y - origin[1]) * self.factor,
            )
            for v in vs
        ]
        coords = []
        for i, (a, b) in enumerate(pts):
            c, d = pts[(i + 1) % len(pts)]
            coords.append((a, b))
            k = vs[i].get("bulge", 0)
            if not k:
                continue
            f = (1 - k * k) / (4 * k)
            cx, cy = (a + c) / 2 - (d - b) * f, (b + d) / 2 + (c - a) * f
            r = hypot(a - cx, b - cy)
            positive(r)
            start, sweep = atan2(b - cy, a - cx), 4 * atan(k)
            count = max(2, ceil(abs(sweep) * sqrt(r / (8 * sag_mm))))
            for j in range(1, count):
                theta = start + sweep * j / count
                coords.append((cx + r * cos(theta), cy + r * sin(theta)))
        shape = Polygon(coords)
        require(shape.is_valid and shape.area > 0, "invalid CAD ring " + key)
        self.log.append(
            {
                "path": key,
                "layer": row["layer"],
                "implicit_closure": not closed,
                "vertices": len(vs),
                "samples": len(coords),
                "sag_mm": sag_mm,
            }
        )
        return shape

    @staticmethod
    def preprocess(regions, phase, limits, protected_points=()):
        return load("preprocess_regions").preprocess(
            regions, phase, protected_points, limits
        )


class Overlay:
    def __init__(self, tolerance_mm):
        positive(tolerance_mm)
        self.tolerance = tolerance_mm

    def compare(self, source, model):
        m = load("overlay")
        a, b = m.lines(source), m.lines(model)
        require(a or b, "no lines to compare")
        return {
            "missing": m.compare(a, b, self.tolerance),
            "extra": m.compare(b, a, self.tolerance),
        }
