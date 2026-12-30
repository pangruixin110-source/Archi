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
    if len(rises) != 32 or any(not isfinite(v) or abs(v - 150) > 0.001 for v in rises):
        return False
    if not probes.get("valid") or not probes.get("solid"):
        return False
    rows = probes.get("points", [])
    if len(rows) != 351 or len({tuple(r[:2]) for r in rows}) != 351:
        return False
    if len(probes.get("edge", [])) != 5 or not all(
        isfinite(y) and wall_y - y >= edge for y in probes["edge"]
    ):
        return False
    return all(
        len(r) == 7
        and all(map(isfinite, r))
        and min(r[2:4]) >= head + reserve - 0.001
        and abs(r[5] - 100) < 0.001
        and abs(slab_top - r[6] - local_thickness) < 0.001
        for r in rows
    )
