"""First-storey conversions only. The floor above is a protected receiver."""

from collections import Counter
from itertools import product
from math import ceil, isfinite
from .stacked import search


def cut_plan(rect, need, barriers):
    from shapely.geometry import box

    x, y, X, Y = rect
    width, length = need
    if not (all(map(isfinite, (*rect, *need))) and X > x and Y > y and min(need) > 0):
        raise ValueError("dimensions")
    if barriers is None:
        raise ValueError("no protection survey")
    options = []
    for left in (0, 0.5, 1):
        for front in (0, 1, 0.5):
            dx = max(0, width - X + x)
            dy = max(0, length - Y + y)
            target = (
                x - left * dx,
                y - front * dy,
                X + (1 - left) * dx,
                Y + (1 - front) * dy,
            )
            extra = box(*target).difference(box(*rect))
            if any(extra.intersection(shape).area > 0.001 for shape in barriers):
                continue
            options.append(dict(target=target, area=extra.area))
    return min(options, key=lambda q: q["area"], default=None)


def convert(floor, original, rect, protected, **params):
    if floor != "1F" or original != 2:
        raise ValueError("only 1F two-flight conversions")
    if protected is None:
        raise ValueError("missing protection map")
    height = params["height"]
    bay = params["bay"]
    opening = params["opening"]
    if abs(rect[2] - rect[0] - bay) > 0.01 or abs(rect[3] - rect[1] - opening) > 0.01:
        raise ValueError("envelope mismatch")
    # Two quarter turns with a transverse middle flight. Unequal riser counts allowed.
    limit = params.get("rise_limit", 150)
    going = params.get("going_limit", 260)
    w = params.get("clear", 1100) + 120
    n = ceil(height / limit)
    triples = [r for r in product(range(3, 19), repeat=3) if sum(r) == n]
    stats = Counter()
    candidates = []
    minimum = float("inf")
    for a, b, c in triples:
        width = 2 * max(1200, w) + (b - 1) * going
        length = (max(a, c) - 1) * going + max(1200, w)
        minimum = min(minimum, width)
        plan = cut_plan(rect, (width, length), protected)
        if plan is None:
            stats["protected"] += 1
        else:
            stats["envelope_only"] += 1
            candidates.append(dict(flights=3, split=[a, b, c], opening=plan))
    # Re-evaluate longer four-flight candidates, with expansion limited by the protection map.
    options = search(**params, counts=(4,))
    extra = search(**dict(params, opening=max(opening, 6200)), counts=(4,))
    four = []
    for row in extra["feasible"]:
        length = row["length"] + 40 + row["pad"]
        plan = cut_plan(rect, (bay, length), protected)
        if plan is None:
            stats["four_blocked"] += 1
            continue
        four.append(dict(row, opening_plan=plan, reserve=max(opening, length) - length))
    four.sort(key=lambda r: r["opening_plan"]["area"])
    return dict(
        three=dict(tried=len(triples), min_width=minimum, options=candidates),
        four=four,
        stats=stats,
        original=options,
    )


def cut_slab(g, rect, target, z0, z1):
    """RhinoCommon. Reject a split slab, unchanged volume or invalid geometry."""
    import Rhino.Geometry as G
    from .fabricate import closed

    if tuple(rect) == tuple(target):
        return g.DuplicateBrep()
    x, y, X, Y = target
    if not (x <= rect[0] < rect[2] <= X and y <= rect[1] < rect[3] <= Y and z0 < z1):
        raise ValueError("cut limits")
    tool = G.Box(
        G.Plane.WorldXY, G.Interval(x, X), G.Interval(y, Y), G.Interval(z0, z1)
    ).ToBrep()
    result = G.Brep.CreateBooleanDifference(g, tool, 0.001)
    if not result or len(result) != 1 or result[0].GetVolume() >= g.GetVolume():
        raise ValueError("cut rejected")
    return closed(result[0])
