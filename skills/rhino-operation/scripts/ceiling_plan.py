#!/usr/bin/env python3
"""Plan horizontal polygonal ceiling strips without modifying a Rhino document.

Requires Shapely. All dimensions share the input model unit. angle is radians.
Use plan(...) in Python.
"""

import argparse
import math


class CeilingLayout:
    def __init__(self, width, height, gap, trim_width, trim_height, angle, tolerance):
        self.width = width
        self.height = height
        self.gap = gap
        self.trim_width = trim_width
        self.trim_height = trim_height
        self.angle = angle
        self.tolerance = tolerance

    def plan(self, loops):
        width = self.width
        height = self.height
        gap = self.gap
        trim_width = self.trim_width
        trim_height = self.trim_height
        angle = self.angle
        tolerance = self.tolerance
        from shapely.geometry import Polygon, box
        from shapely.affinity import rotate, translate
        from shapely.ops import unary_union

        if (
            not loops
            or min(width, height, trim_width, trim_height, tolerance) <= 0
            or gap < 0
        ):
            raise ValueError(
                "Expected nonempty rings and positive dimensions (gap >= 0)"
            )
        values = [width, height, gap, trim_width, trim_height, angle, tolerance]
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Nonfinite parameter")
        origin = tuple(loops[0][0])
        if len(origin) != 3:
            raise ValueError("Expected XYZ coordinates")
        ox, oy, z = origin
        rings = []
        for loop in loops:
            if len(loop) < 4 or any(len(p) != 3 for p in loop):
                raise ValueError("Expected closed XYZ rings")
            if any(not all(math.isfinite(v) for v in p) for p in loop):
                raise ValueError("Nonfinite coordinate")
            if any(abs(p[2] - z) > tolerance for p in loop):
                raise ValueError("Only coplanar horizontal input supported")
            if math.dist(loop[0], loop[-1]) > tolerance:
                raise ValueError("Open boundary")
            coords = [(p[0] - ox, p[1] - oy) for p in loop]
            coords[-1] = coords[0]
            ring = Polygon(coords)
            if not ring.is_valid or ring.area <= tolerance**2:
                raise ValueError("Invalid boundary ring")
            rings.append(ring)
        # Disjoint or strictly nested rings only. Odd/even nesting allows islands.
        for i, a in enumerate(rings):
            for b in rings[i + 1 :]:
                if a.boundary.intersects(b.boundary) or (
                    a.intersects(b) and not a.contains(b) and not b.contains(a)
                ):
                    raise ValueError("Crossing/touching boundary rings")
        area = rings[0]
        for ring in rings[1:]:
            area = area.symmetric_difference(ring)
        region = rotate(area, -angle, origin=(0, 0), use_radians=True)
        core = region.buffer(-trim_width, join_style=2)
        if core.is_empty:
            raise ValueError("Trim consumes the region")
        trim = region.difference(core)

        def polygons(g):
            if g.is_empty:
                return []
            if g.geom_type == "Polygon":
                return [g]
            if hasattr(g, "geoms"):
                return [p for child in g.geoms for p in polygons(child)]
            return []

        pieces = []
        local_items = []

        def add(g, role, h):
            for polygon in polygons(g):
                if polygon.area <= tolerance**2:
                    continue
                local_items.append((role, polygon))
                world = translate(
                    rotate(polygon, angle, origin=(0, 0), use_radians=True), ox, oy
                )
                pieces.append(
                    {
                        "role": role,
                        "height": h,
                        "outer": list(world.exterior.coords),
                        "holes": [list(r.coords) for r in world.interiors],
                    }
                )

        add(trim, "trim", trim_height)
        a, b, c, d = core.bounds
        pitch = width + gap
        centers = {}
        for role, lo, hi in [("horizontal", b, d), ("vertical", a, c)]:
            n = int(math.floor((hi - lo - width) / pitch)) + 1
            centers[role] = []
            if n <= 0:
                continue
            start = (hi + lo - (n - 1) * pitch) / 2
            for i in range(n):
                v = start + i * pitch
                centers[role].append(v)
                strip = (
                    box(a - width, v - width / 2, c + width, v + width / 2)
                    if role == "horizontal"
                    else box(v - width / 2, b - width, v + width / 2, d + width)
                )
                add(core.intersection(strip), role, height)
        bars = [p for role, p in local_items if role != "trim"]
        if not bars:
            raise ValueError("No strips fit the region")
        outside = sum(p.difference(region).area for _, p in local_items)
        overlap = sum(p.intersection(trim).area for p in bars)
        contact = max(p.distance(trim) for p in bars)
        counts = {
            role: sum(r == role for r, _ in local_items)
            for role in ("trim", "horizontal", "vertical")
        }
        # Dimensional area tolerance; caller still verifies Rhino readback.
        area_tolerance = max(tolerance**2, region.length * tolerance)
        if outside > area_tolerance or overlap > area_tolerance or contact > tolerance:
            raise ValueError("Plan failed containment/contact verification")
        return {
            "z": z,
            "origin": [ox, oy],
            "angle": angle,
            "pitch": pitch,
            "parameters": dict(
                width=width,
                height=height,
                gap=gap,
                trim_width=trim_width,
                trim_height=trim_height,
            ),
            "items": pieces,
            "centers_local": centers,
            "verification": dict(
                counts=counts,
                region_area=region.area,
                core_area=core.area,
                trim_area=trim.area,
                outside_area=outside,
                trim_overlap_area=overlap,
                max_contact_distance=contact,
                core_components=len(polygons(core)),
            ),
        }


def plan(loops, width, height, gap, trim_width, trim_height, angle=0.0, tolerance=0.01):
    return CeilingLayout(
        width, height, gap, trim_width, trim_height, angle, tolerance
    ).plan(loops)
