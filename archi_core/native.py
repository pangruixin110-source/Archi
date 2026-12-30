"""Load only in Rhino Python, after producing plans in the offline environment."""

from .kernel import load


class NativeBuilder:
    def __init__(self, tolerance_mm):
        from math import isfinite

        if not isfinite(tolerance_mm) or tolerance_mm <= 0:
            raise ValueError("invalid tolerance")
        self.tolerance = tolerance_mm

    def shell(self, plan, origin=(0, 0, 0), air_columns=None):
        return load("planar_solids").build_staged_shell(
            plan, origin, self.tolerance, air_columns=air_columns
        )

    def wall(self, plan, origin=(0, 0), allow_split=False):
        if len(origin) != 2:
            raise ValueError("wall plan already contains absolute Z")
        m = load("wall_shells")
        fn = (
            m.build_wall_shell_with_staged_fallback
            if allow_split
            else m.build_wall_shell
        )
        parts = fn(plan, origin, self.tolerance)
        if not all(b.IsValid and b.IsSolid for b in parts):
            raise ValueError("invalid wall after transform")
        return parts

    def window(self, outline, floor, opening):
        from Rhino.Geometry import Transform

        a, b = opening.limits(floor)
        parts = load("rhino_geometry").window_geometry(
            outline,
            floor.upper - floor.base,
            a - floor.base,
            floor.upper - b,
            self.tolerance,
        )
        move = Transform.Translation(0, 0, floor.base)
        for part in parts.values():
            if not part.Transform(move) or not part.IsValid:
                raise ValueError("invalid window placement")
        return parts
