"""First-storey four-flight landing balance with protected far boundary."""

from math import ceil, isfinite
from .first_storey import cut_plan


def balance(
    floor,
    rect,
    barriers,
    height,
    soffit,
    plate,
    going,
    head=2250,
    minimum_reserve=20,
    web=8,
    landing=1200,
):
    if (
        floor != "1F"
        or not all(
            isfinite(x) and x > 0
            for x in [height, soffit, plate, going, head, minimum_reserve, web, landing]
        )
        or going < 260
        or landing < 1200
    ):
        raise ValueError("invalid first-storey problem")
    candidates = []
    for mid in range(
        ceil(head + plate + minimum_reserve), int(soffit - head - minimum_reserve) + 1
    ):
        first = mid / 16
        if not plate <= first <= 150:
            continue
        upper = mid + 8 * first
        count = ceil((height - upper) / 150)
        if not 8 <= count <= 18:
            continue
        last = (height - upper) / count
        if not plate <= last <= 150:
            continue
        length = (count - 1) * going + 2 * web + landing
        plan = cut_plan(rect, (rect[2] - rect[0], length), barriers)
        if not plan or abs(plan["target"][1] - rect[1]) > 0.001:
            continue
        candidates.append(
            dict(
                levels=[0, mid / 2, mid, upper, height],
                risers=[8, 8, 8, count],
                rises=[first] * 3 + [last],
                web=web,
                upper_pad=landing,
                opening_plan=plan,
                margin=min(mid - plate, soffit - mid) - head,
            )
        )
    if not candidates:
        raise ValueError("no balanced first-storey stack")
    return sorted(candidates, key=lambda r: (-r["margin"], r["opening_plan"]["area"]))
