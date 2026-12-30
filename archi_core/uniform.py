"""Geometry screening for equal risers. Local slab variants require separate structural review."""

from math import isfinite
from itertools import product
from collections import Counter


def screen(
    floor,
    height,
    opening,
    boundary,
    slab=150,
    plate=100,
    going=260,
    landing=1300,
    head=2250,
    reserve=25,
    edge=100,
    variants=(),
):
    if (
        floor != "1F"
        or not all(
            isfinite(v) and v > 0
            for v in (
                height,
                opening,
                boundary,
                slab,
                plate,
                going,
                landing,
                head,
                reserve,
                edge,
            )
        )
        or going < 260
        or landing < 1200
    ):
        raise ValueError("invalid scope or geometry")
    if any(not 0 < t < slab for t in variants):
        raise ValueError("invalid local thickness")
    results = []
    for t in (slab, *variants):
        rejects = Counter()
        accepted = []
        for runs in product(range(3, 19), repeat=4):
            rise = height / sum(runs)
            length = (max(runs) - 1) * going + 40 + landing
            depth = max(length, opening)
            mid = sum(runs[:2]) * rise
            above = height - t - mid
            below = mid - plate
            if rise > 150:
                rejects["rise"] += 1
            elif boundary - depth < edge:
                rejects["rear"] += 1
            elif min(above, below) < head + reserve:
                rejects["headroom"] += 1
            elif rise < plate:
                rejects["fold"] += 1
            else:
                accepted.append(
                    dict(
                        risers=runs,
                        rise=rise,
                        mid=mid,
                        above=above,
                        below=below,
                        wall=boundary - depth,
                        thickness=t,
                    )
                )
        results.append(dict(thickness=t, failed=rejects, accepted=accepted))
    return results


def verify_trial(
    rises, probes, *, slab_top, local_thickness, head=2250, reserve=25, edge=100, wall_y
):
    """Check the 32-riser trial in mm, with the first floor at zero."""

    def numeric(values, count):
        return (
            isinstance(values, (tuple, list))
            and len(values) == count
            and all(type(v) in (float, int) and isfinite(v) for v in values)
        )

    if not numeric((slab_top, local_thickness, head, reserve, edge, wall_y), 6):
        return False
    if min(local_thickness, head) <= 0 or min(reserve, edge) < 0:
        return False
    if not numeric(rises, 32) or any(abs(v - 150) > 0.001 for v in rises):
        return False
    if abs(sum(rises) - slab_top) > 0.001:
        return False
    if (
        not isinstance(probes, dict)
        or probes.get("valid") is not True
        or probes.get("solid") is not True
    ):
        return False
    rows = probes.get("points")
    if not isinstance(rows, (tuple, list)) or len(rows) != 351:
        return False
    if not all(numeric(r, 7) for r in rows) or len({tuple(r[:2]) for r in rows}) != 351:
        return False
    edges = probes.get("edge")
    if not numeric(edges, 5) or any(wall_y - y < edge for y in edges):
        return False
    mid = sum(rises[:16])
    return all(
        min(below, above) >= head + reserve - 0.001
        and abs(top - mid) <= 0.001
        and abs(plate - 100) <= 0.001
        and abs(top - plate - below) <= 0.001
        and abs(soffit - top - above) <= 0.001
        and abs(slab_top - soffit - local_thickness) <= 0.001
        for _, _, below, above, top, plate, soffit in rows
    )
