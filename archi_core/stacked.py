"""Bounded search for aligned, alternating stair flights, dimensions in mm."""

from collections import Counter
from itertools import product
from math import ceil, isfinite


def search(
    height,
    bay,
    opening,
    soffit,
    *,
    head=2250,
    clear=1100,
    rise_limit=150,
    going_limit=260,
    near=1300,
    allow_wall=False,
    widths=(1200, 1240, 1260, 1280),
    goings=(260, 265, 270, 280),
    plates=(100, 120, 150, 200),
    pads=(1200, 1250, 1300),
    counts=(2, 3, 4, 5, 6),
):
    if not all(
        isfinite(x) and x > 0
        for x in (
            height,
            bay,
            opening,
            soffit,
            head,
            clear,
            rise_limit,
            going_limit,
            near,
        )
    ):
        raise ValueError("invalid envelope")
    failed = Counter()
    rows = []
    for flights in counts:
        if flights < 2:
            raise ValueError("flight count")
        for steps in range(max(3, ceil(height / rise_limit / flights)), 19):
            rise = height / (flights * steps)
            for width, going, plate, pad in product(widths, goings, plates, pads):
                length = (steps - 1) * going
                free = width - 120
                reserve = opening - length - 40 - pad
                stack = height * 2 / flights
                checks = [
                    ("exit alignment", flights % 2 == 0),
                    ("clear width", free >= clear and 2 * width + 140 <= bay),
                    ("going", going >= going_limit),
                    ("opening", reserve >= 0),
                    ("landing", min(near, pad) >= max(1200, free + 160)),
                    ("fold", 0 < plate <= rise),
                    (
                        "head",
                        flights == 2
                        or (stack - plate >= head and soffit - height + stack >= head),
                    ),
                    ("wall", flights == 2 or allow_wall),
                ]
                for reason, ok in checks:
                    if not ok:
                        failed[str(flights) + "/" + reason] += 1
                        break
                else:
                    rows.append(
                        dict(
                            flights=flights,
                            steps=steps,
                            rise=rise,
                            going=going,
                            width=width,
                            plate=plate,
                            pad=pad,
                            near=near,
                            free=free,
                            reserve=reserve,
                            length=length,
                            stack=stack,
                        )
                    )
    rows.sort(
        key=lambda r: (r["flights"], -r["free"], -r["pad"], -r["going"], r["plate"])
    )
    return dict(rejected=failed, feasible=rows, total=sum(failed.values()) + len(rows))


def folded(n, going, rise, plate, lip, first=False, *, web=20):
    if n < 3 or not 0 < web <= lip or not 0 < plate <= rise:
        raise ValueError("fold")
    end = (n - 1) * going + lip
    top = []
    bottom = [(0, 0 if first else -plate)]
    for i in range(n):
        h = (i + 1) * rise
        top.extend([(i * going, h), ((i + 1) * going if i < n - 1 else end, h)])
        bottom.extend([(i * going + web, bottom[-1][1]), (i * going + web, h - plate)])
    bottom.append((end, n * rise - plate))
    return top + list(reversed(bottom)) + [top[0]]


def verify(rows, widths, *, head=2250, clear=1100, min_going=260, counts=(8, 8, 8, 8)):
    """Independent four-flight readback. Require four width series and seven component records."""
    if len(rows) != 7 or sorted(map(len, rows.values())) != sorted(
        [1, 1, 1] + [n - 1 for n in counts]
    ):
        raise ValueError("missing tread or landing")
    if len(widths) != 4 or any(
        len(s) != 39 or any(v is None or not isfinite(v) for v in s) for s in widths
    ):
        raise ValueError("rail sections incomplete")
    faces = [r for group in rows.values() for r in group]
    if any(
        not r["overhead"] or any(h is None or not isfinite(h[0]) for h in r["overhead"])
        for r in faces
    ):
        raise ValueError("missing headroom")
    gaps = [h[0] for r in faces for h in r["overhead"]]
    depths = [r["depth"] for group in rows.values() if len(group) > 1 for r in group]
    landings = [r["depth"] for group in rows.values() if len(group) == 1 for r in group]
    narrow = min(map(min, widths))
    return dict(
        minimum=min(gaps),
        samples=len(gaps),
        reserve=min(gaps) - head,
        going=min(depths),
        landing=min(landings),
        width=narrow,
        passed=min(gaps) >= head - 0.001
        and min(depths) >= min_going - 0.001
        and min(landings) >= 1200
        and narrow >= clear,
    )
