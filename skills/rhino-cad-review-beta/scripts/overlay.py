"""Compare registered, role-tagged polylines in millimetres."""
import argparse
import json
import math
from pathlib import Path

from shapely.geometry import LineString
from shapely.ops import unary_union


def lines(rows):
    parsed = []
    for row in rows:
        points = row["points"]
        if not all(len(p) == 2 and all(math.isfinite(v) for v in p) for p in points):
            raise ValueError(f"Invalid 2D coordinates for {row['id']}")
        shape = LineString(points)
        if not shape.is_empty and shape.length:
            parsed.append((row, shape))
    return parsed


def parts(shape):
    if shape.geom_type == "LineString":
        if shape.length:
            yield shape
    elif hasattr(shape, "geoms"):
        for part in shape.geoms:
            yield from parts(part)


def compare(rows, opposing, tol):
    masks = {
        role: unary_union([line for row, line in opposing if row["role"] == role]).buffer(tol)
        for role in {row["role"] for row, _ in opposing}
    }
    findings = []
    for row, line in rows:
        mask = masks.get(row["role"])
        gap = line if mask is None else line.difference(mask)
        if gap.length > 1e-7:
            findings.append(dict(id=row["id"], role=row["role"], length_mm=gap.length,
                                 parts=[list(p.coords) for p in parts(gap)]))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("input", "report", "svg"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    source, model = lines(data["source"]), lines(data["model"])
    tol = float(data["tolerance_mm"])
    if not math.isfinite(tol) or tol <= 0 or not (source or model):
        parser.error("Provide a positive tolerance and at least one nonzero polyline.")
    missing = compare(source, model, tol)
    extra = compare(model, source, tol)
    report = dict(tolerance_mm=tol, source_count=len(source), model_count=len(model),
                  missing=missing, extra=extra)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    minx, miny, maxx, maxy = unary_union([g for _, g in source + model]).bounds
    pad = max(maxx-minx, maxy-miny, 1)*.025
    paths = []

    def draw(segments, color):
        for ps in segments:
            coords = " ".join(f"{x:.9g},{-y:.9g}" for x, y in ps)
            paths.append(f'<polyline points="{coords}" stroke="{color}"/>')

    draw((g.coords for _, g in source), "#808891")
    draw((g.coords for _, g in model), "#2175a5")
    draw((p for row in missing for p in row["parts"]), "#dc6803")
    draw((p for row in extra for p in row["parts"]), "#9033a5")
    frame = f"{minx-pad} {-maxy-pad} {maxx-minx+2*pad} {maxy-miny+2*pad}"
    args.svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{frame}">'
                        f'<g fill="none" stroke-width="{pad/15}">' + "".join(paths) + "</g></svg>")


if __name__ == "__main__":
    main()
