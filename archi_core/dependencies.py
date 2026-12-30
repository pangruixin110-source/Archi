"""Recompute a contiguous stack from one storey change. Millimetres, absolute Z."""
from copy import deepcopy
from dataclasses import replace
from math import isclose
from .model import Storey, Wall, Column, Slab, Stair, Railing, positive, require
from .revision import bands


def restack(levels, target, height):
    positive(height)
    stack = list(levels)
    require(len(stack) == len({s.key for s in stack}), "duplicate level")
    require(all(a.upper == b.base for a,b in zip(stack,stack[1:])), "disconnected stack")
    require(any(s.key == target for s in stack), "unknown level")
    z = stack[0].base
    result = {}
    for s in stack:
        top = z + (height if s.key == target else s.upper - s.base)
        result[s.key] = Storey(s.key, z, top)
        z = top
    return result


def propagate(levels, target, height, members, spans=None, max_rise=None):
    """members per level. spans maps (level,column) to last supported storey."""
    levels = list(levels)
    original = {s.key:s for s in levels}
    changed = restack(levels,target,height)
    require(members.keys() <= changed.keys(), "unknown member floor")
    spans = spans or {}
    result = {}
    for key, items in members.items():
        old, new = original[key], changed[key]
        dz = new.base-old.base
        def update(item):
            if isinstance(item, Wall):
                require(item.storey == old, "wall level")
                return replace(item,storey=new)
            if isinstance(item, Slab):
                return replace(item,bottom=item.bottom+dz,top=item.top+dz)
            if isinstance(item, Column):
                end = spans.get((key,item.key),key)
                return replace(item,bottom=item.bottom+dz,
                               top=item.top+changed[end].upper-original[end].upper)
            if isinstance(item, Stair):
                positive(*item.rises)
                require(isclose(item.start_z,old.base) and
                        isclose(sum(item.rises),old.upper-old.base), "partial stair")
                ratio = (new.upper-new.base)/(old.upper-old.base)
                rises = tuple(h*ratio for h in item.rises)
                require(max_rise is None or max(rises)<=max_rise,"rise limit")
                return replace(item,start_z=new.base,rises=rises)
            if isinstance(item,Railing):
                return replace(item,stair=update(item.stair))
            raise TypeError(type(item).__name__)
        result[key] = tuple(update(i) for i in items)
    return changed,result


def retarget_plan(plan, target, height, door_height):
    """Adjust staged wall plans. Fixed sill/door, upper-relative head and slab soffit."""
    positive(door_height)
    levels = sorted((Storey(k,p['z'],p['z']+p['height']) for k,p in plan.items()),
                    key=lambda s:s.base)
    updated = restack(levels,target,height)
    result = deepcopy(plan)
    for s in levels:
        row = result[s.key]
        n = updated[s.key]
        dz = n.base-s.base
        dt = n.upper-s.upper
        if not dz and not dt:
            continue
        zmap = {}
        for z,shift in [(s.base,dz),(row['window_sill'],dz),(s.base+door_height,dz),
                        (row['window_head'],dt),(row['wall_top'],dt)]:
            require(z not in zmap or zmap[z]==z+shift,"coincident constraints")
            zmap[z]=z+shift
        keys=sorted(zmap)
        require(all(zmap[a]<zmap[b] for a,b in zip(keys,keys[1:])),"band inversion")
        for c in row['components']:
            origin = c['origin'][2]
            def local(v):
                match = [k for k in keys if abs(k-(origin+v))<1e-6]
                require(len(match)==1,"unbound elevation")
                return zmap[match[0]]-origin-dz
            for lv in c['component']['levels']:
                lv['z0'],lv['z1']=local(lv['z0']),local(lv['z1'])
            for cap in c['component']['caps']:
                cap['z']=local(cap['z'])
            c['origin'][2]+=dz
            c['component']['expected_volume']=sum((b-a)*g.area for (a,b),g in bands(c).items())
        row.update(z=n.base,height=n.upper-n.base,window_sill=row['window_sill']+dz,
                   window_head=row['window_head']+dt,wall_top=row['wall_top']+dt)
    return result


def member_schedule(levels, target, height, records, max_rise=None):
    """Propose GUID changes for bound historical columns and stair assemblies."""
    levels=list(levels)
    updated=restack(levels,target,height)
    old={s.key:s for s in levels}
    actions,review={},{}
    for guid,attrs in records.items():
        key=attrs.get("AIFloor")
        if key not in old:
            review[guid]="unbound storey"
            continue
        s,n=old[key],updated[key]
        if s==n:
            continue
        dz=n.base-s.base
        item=dict(floor=key,base=n.base,translate_z=dz,upper=n.upper)
        role=attrs.get("AIRole")
        if role=="column_solid":
            if not (isclose(float(attrs.get("FloorBase","nan")),s.base,abs_tol=.001)
                    and isclose(float(attrs.get("FloorHeight","nan")),s.upper-s.base,abs_tol=.001)):
                review[guid]="column constraints"
                continue
            item.update(height=n.upper-n.base)
        elif role=="stair_solid":
            top=attrs.get("StairUpperFloor")
            count=int(attrs.get("StairRiserCount",0))
            if (top not in old or old[top].base!=s.upper or count<=0 or
                    not isclose(float(attrs.get("StairRiser",0))*count,s.upper-s.base,abs_tol=.001)):
                review[guid]="nonstandard flight"
                continue
            rise=(n.upper-n.base)/count
            if max_rise is not None and rise>max_rise:
                review[guid]="rise limit"
                continue
            item.update(count=count,rise=rise,core=attrs.get("StairCore"))
        else:
            review[guid]="unsupported binding"
            continue
        actions[guid]=dict(item,role=role)
    return dict(actions=actions,review=review)
