"""Calculate window limits from explicit building/storey levels. No Rhino/file edits.
CLI: python window_levels.py input.json NEW_OUTPUT.json --sill SILL --head-drop DROP
Offsets are caller inputs; no project dimensions are universal defaults.
"""

import math


def _number(value, label):
    if isinstance(value, bool):
        raise ValueError(label + " must be a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(label + " must be finite")
    return value


class WindowRule:
    def __init__(self, sill, head_drop):
        self.sill = sill
        self.head_drop = head_drop

    def calculate(self, rows):
        sill = self.sill
        head_drop = self.head_drop
        sill = _number(sill, "sill")
        head_drop = _number(head_drop, "head_drop")
        if sill < 0 or head_drop < 0:
            raise ValueError("Offsets must be non-negative")
        result = []
        for row in rows:
            base, upper = _number(row["base"], "base"), _number(row["upper"], "upper")
            if upper <= base:
                raise ValueError("Upper floor must be above this floor")
            mode = row.get("mode", "relative")
            if mode == "preserve":
                bottom = _number(row["bottom"], "bottom")
                top = _number(row["top"], "top")
            else:
                offset = _number(row.get("sill", sill), "row sill")
                if offset < 0:
                    raise ValueError("Sill offset must be non-negative")
                bottom = base + offset
                if mode == "relative":
                    drop = _number(row.get("head_drop", head_drop), "row head_drop")
                    if drop < 0:
                        raise ValueError("Head drop must be non-negative")
                    top = upper - drop
                elif mode == "fixed-size":
                    top = bottom + _number(row["height"], "height")
                else:
                    raise ValueError("Unknown window rule: " + str(mode))
                if bottom < base or top > upper:
                    raise ValueError(
                        "Window exceeds storey limits; inspect exceptions explicitly"
                    )
            if top <= bottom:
                raise ValueError("Non-positive window height")
            result.append(
                {
                    **row,
                    "mode": mode,
                    "base": base,
                    "upper": upper,
                    "bottom": bottom,
                    "top": top,
                    "height": top - bottom,
                    "unchanged": mode == "preserve",
                }
            )
        return result


def calculate(rows, sill, head_drop):
    return WindowRule(sill, head_drop).calculate(rows)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--sill", required=True, type=float)
    ap.add_argument("--head-drop", required=True, type=float)
    args = ap.parse_args()
    data = json.loads(Path(args.input).read_text())
    rows = data["rows"] if isinstance(data, dict) else data
    output = calculate(rows, args.sill, args.head_drop)
    with Path(args.output).open("x") as stream:
        json.dump({"rows": output}, stream, ensure_ascii=False, indent=2)
