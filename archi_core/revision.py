"""Compare registered CAD profiles; retain only one-to-one geometric matches."""
from collections import Counter
from math import isfinite
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely.affinity import translate


def bands(row):
    x, y, z = row["origin"]
    result = {}
    for level in row["component"]["levels"]:
        key = (z + level["z0"], z + level["z1"])
        if key in result or not key[0] < key[1]:
            raise ValueError("invalid height band")
        shapes = [translate(Polygon(p["outer"], p.get("holes", [])), x, y)
                  for p in level["polygons"]]
        if any(not p.is_valid for p in shapes):
            raise ValueError("invalid CAD profile")
        result[key] = unary_union(shapes)
    if not result:
        raise ValueError("empty component")
    return result


def wall_delta(before, after, area_mm2=0, anchor_mm=0):
    if not all(isfinite(t) and t >= 0 for t in (area_mm2, anchor_mm)):
        raise ValueError("tolerance")
    if before.keys() != after.keys() or not before:
        raise ValueError("confirm missing or added floors before deletion")
    out = {}
    for floor in after:
        def index(plan):
            rows = plan[floor]["components"]
            mapping = {r["index"]: (r["origin"], bands(r)) for r in rows}
            if len(mapping) != len(rows):
                raise ValueError("duplicate component")
            return mapping
        prior = index(before)
        keep, build = {}, []
        for i, (origin, current) in index(after).items():
            for j, (point, old) in prior.items():
                if (max(abs(x-y) for x, y in zip(origin, point)) <= anchor_mm
                        and old.keys() == current.keys()
                        and all(current[h].symmetric_difference(old[h]).area <= area_mm2
                                for h in old)):
                    keep[i] = j
                    break
            else:
                build.append(i)
                continue
            del prior[keep[i]]
        out[floor] = dict(old_keep=list(keep.values()), new_keep=list(keep),
                          old_remove=list(prior), new_build=build)
    return out


def vector_delta(old, new, layers, grid_mm):
    """Registered XY leaves. Compare multiplicities and ignore direction, not layers."""
    if not isfinite(grid_mm) or grid_mm <= 0:
        raise ValueError("grid")
    def inventory(rows):
        c = Counter()
        for row in rows:
            if row["layer"] not in layers:
                continue
            xy = tuple((round(x/grid_mm),round(y/grid_mm)) for x,y in row["xy"])
            if len(xy) < 2:
                raise ValueError("short curve")
            c[row["layer"], min(xy, xy[::-1])] += 1
        return c
    result = {}
    for key in sorted(old.keys() | new.keys()):
        if key not in old or key not in new:
            result[key] = {"review": "missing frame"}
            continue
        a, b = inventory(old[key]), inventory(new[key])
        result[key] = {name:dict(Counter(k[0] for k in c.elements()))
                       for name,c in (("removed",a-b),("added",b-a),("kept",a&b))}
    return result


def read_dxf(path, frames, layers, chord_mm):
    """Millimetre DXF. Frame assignment by curve bounds centre. Return unmatched handles."""
    import ezdxf
    from ezdxf.path import make_path
    if not isfinite(chord_mm) or chord_mm<=0:
        raise ValueError("chord tolerance")
    doc = ezdxf.readfile(path)
    if doc.units != 4:
        raise ValueError("DXF must use mm")
    rows = {k:[] for k in frames}
    rejected = []
    def walk(e, inherited, handle, depth):
        layer = e.dxf.layer if e.dxf.layer != "0" else inherited
        if e.dxftype()=="INSERT":
            if depth>=16:
                raise ValueError("nested block depth")
            for ref in (e.multi_insert() if e.mcount>1 else [e]):
                def skip(entity, reason):
                    rejected.append([handle,str(reason)])
                for child in ref.virtual_entities(skipped_entity_callback=skip):
                    walk(child,layer,handle,depth+1)
            return
        if layer not in layers:
            return
        try:
            pts=list(make_path(e).flattening(distance=chord_mm))
        except (ValueError,TypeError,AttributeError) as exc:
            rejected.append([handle,str(exc)])
            return
        if len(pts)<2:
            rejected.append([handle,"empty"])
            return
        x,y = [(min(v)+max(v))/2 for v in zip(*[(p.x,p.y) for p in pts])]
        matches=[k for k,(u,v,X,Y) in frames.items() if u<=x<X and v<=y<Y]
        if len(matches)!=1:
            rejected.append([handle,"unassigned or ambiguous"])
            return
        k=matches[0]
        u,v,_,_=frames[k]
        rows[k].append(dict(layer=layer,id=handle,xy=[[p.x-u,p.y-v] for p in pts]))
    for entity in doc.modelspace():
        walk(entity,"0",entity.dxf.handle,0)
    return rows,rejected


def plan_update(before,after,area_mm2=0,anchor_mm=0,axis_grid_mm=.01):
    """Wall operations and changed horizontal opening axes, in source indices."""
    result=wall_delta(before,after,area_mm2,anchor_mm)
    if not isfinite(axis_grid_mm) or axis_grid_mm<=0:
        raise ValueError("axis grid")
    for floor,row in result.items():
        for group in ("window_axes","doors"):
            def inventory(plan):
                p=plan[floor]
                z=(p["window_sill"],p["window_head"]) if group=="window_axes" else (p["z"],p.get("door_height"))
                return Counter((tuple(sorted(tuple(round(x/axis_grid_mm) for x in pt) for pt in pair)),z)
                               for pair in p[group])
            a,b=inventory(before),inventory(after)
            row[group]=dict(added=list((b-a).elements()),removed=list((a-b).elements()),
                            retained=sum((a&b).values()))
    return result


def dispatch(before,after,adapter,**tolerances):
    """Build changed rows first, then hand one batch to a project-specific writer."""
    changes=plan_update(before,after,**tolerances)
    build={}
    for floor,row in changes.items():
        targets=set(row["new_build"])
        for c in after[floor]["components"]:
            if c["index"] in targets:
                geometry=adapter.build_wall(floor,c,after[floor])
                if geometry is None:
                    raise ValueError("failed wall build")
                build[floor,c["index"]]=geometry
    if not build and not any(row["old_remove"] or any(
            row[r][op] for r in ("window_axes","doors") for op in ("added","removed"))
            for row in changes.values()):
        return None
    return adapter.commit(changes,build,after)
