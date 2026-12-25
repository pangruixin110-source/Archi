"""Plan exposed horizontal caps from staged XY material polygons (Shapely 2).
No snapping, repairs, document changes or file writes are performed by plan_stages.
CLI: python plan_stages.py input-levels.json output-component.json
"""
import json
import math


def plan_stages(levels):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    if not levels:
        raise ValueError('No height stages')

    def ring(points):
        if len(points) < 4 or list(points[0]) != list(points[-1]):
            raise ValueError('Polygon rings must be explicitly closed')
        if any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in points):
            raise ValueError('Expected finite XY coordinates')
        return points

    def polygons(g):
        if g.is_empty:
            return []
        if g.geom_type == 'Polygon':
            return [g]
        return [p for part in g.geoms for p in polygons(part)]

    def serialize(g):
        return [{'outer': list(p.exterior.coords),
                 'holes': [list(h.coords) for h in p.interiors]}
                for p in polygons(g)]

    stages, regions = [], []
    for lv in levels:
        z0, z1 = lv['z0'], lv['z1']
        if not all(math.isfinite(v) for v in (z0, z1)) or z1 <= z0:
            raise ValueError('Each stage must have finite z1 > z0')
        if stages and z0 != stages[-1]['z1']:
            raise ValueError('Stages must be ordered and contiguous; represent gaps as empty polygons')
        ps = [Polygon(ring(p['outer']), [ring(h) for h in p.get('holes', [])])
              for p in lv['polygons']]
        if any(not p.is_valid or p.area <= 0 for p in ps):
            raise ValueError('Invalid or degenerate polygon; inspect source instead of buffer(0)')
        g = unary_union(ps)
        if abs(sum(p.area for p in ps) - g.area) > max(1e-8, g.area * 1e-10):
            raise ValueError('Overlapping polygons within a material stage')
        stages.append({'z0': z0, 'z1': z1, 'polygons': serialize(g)})
        regions.append(g)
    volume = sum((lv['z1'] - lv['z0']) * g.area for lv, g in zip(stages, regions))
    if volume <= 0:
        raise ValueError('Empty material volume')
    caps = []

    def cap(z, g):
        ps = serialize(g)
        if ps:
            caps.append({'z': z, 'polygons': ps})

    cap(stages[0]['z0'], regions[0])
    for i in range(1, len(stages)):
        # Two directed differences preserve boundaries where the two exposed sides touch.
        cap(stages[i]['z0'], regions[i - 1].difference(regions[i]))
        cap(stages[i]['z0'], regions[i].difference(regions[i - 1]))
    cap(stages[-1]['z1'], regions[-1])
    return {'levels': stages, 'caps': caps, 'expected_volume': volume}


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input')
    ap.add_argument('output')
    args = ap.parse_args()
    dest = Path(args.output)
    if dest.exists():
        raise FileExistsError(dest)
    data = json.loads(Path(args.input).read_text())
    component = plan_stages(data['levels'] if isinstance(data, dict) else data)
    with dest.open('x') as stream:
        json.dump(component, stream, ensure_ascii=False, indent=2)
