"""Constrained flight selection, fixed sections and local interference planning (mm)."""
from math import ceil, isfinite


def choose_rises(height, original, runs, max_rise, min_going, minimum=3):
    """Keep the existing count if feasible. Minimize pitch variation on ties."""
    if minimum<2 or not isinstance(original,int) or original<1 or not runs or not all(isfinite(v) and v>0 for v in (height,max_rise,min_going,*runs)):
        raise ValueError('invalid flight limits')
    cap=[int(x/min_going+1e-8)+1 for x in runs]
    lower=max(ceil(height/max_rise),minimum*len(runs))
    if lower>sum(cap):
        raise ValueError('insufficient run; layout revision required')
    n=min(sum(cap),max(original,lower))
    counts=[minimum]*len(runs)
    if min(cap)<minimum:
        raise ValueError('short flight')
    while sum(counts)<n:
        i=max((i for i in range(len(runs)) if counts[i]<cap[i]),
              key=lambda i:runs[i]/(counts[i]-1))
        counts[i]+=1
    return dict(total=n,rise=height/n,counts=counts,goings=[x/(m-1) for x,m in zip(runs,counts)])


def outline(run,count,rise,depth,lip=1.0):
    """Return a closed local profile. Fixed vertical end depth at landing interfaces."""
    if count<2 or not 0<lip<run or depth<=rise or rise<=0:
        raise ValueError('infeasible stair profile')
    points=[(0,-depth)]
    for i in range(count):
        points.extend([(i*(run-lip)/(count-1),rise*(i+1)),
                       ((i+1)*(run-lip)/(count-1) if i<count-1 else run,rise*(i+1))])
    points.extend([(run,count*rise-depth),points[0]])
    return points


def wall_stop(wall,soffit):
    if not all(isfinite(x) for x in (wall,soffit)):
        raise ValueError('missing interface')
    return min(wall,soffit)


def cut_plan(slab, tread_zones, columns, soffit, clearance, margin=0):
    """Return planar cut polygons. Stop on disconnected slabs or penetration of columns."""
    from shapely.ops import unary_union
    if not slab.is_valid or clearance<=0 or margin<0:
        raise ValueError('invalid input')
    obstacles=unary_union(list(columns))
    low=[p for p,z in tread_zones if z<=soffit+clearance and z>soffit-clearance]
    required=unary_union(low).buffer(margin,join_style=2).intersection(slab)
    if not obstacles.is_empty and required.intersection(obstacles).area>.01:
        raise ValueError('column in stair envelope')
    remaining=slab.difference(required)
    if not obstacles.is_empty:remaining=remaining.difference(obstacles)
    if remaining.geom_type!='Polygon' or remaining.is_empty or not remaining.is_valid:
        raise ValueError('disconnected deck')
    return required,remaining


def clearance_report(samples, limit, required_cores):
    """Fail closed on missing flights. A missed ray means no obstacle within its trace."""
    if not isfinite(limit) or limit<=0:
        raise ValueError("clearance threshold")
    stats={}
    for sample in samples:
        core=sample['core']
        row=stats.setdefault(core,dict(tested=0,minimum=None,blocked=[]))
        row['tested']+=1
        if sample['hit'] is None:
            continue
        distance=sample['hit'][0]
        if not isfinite(distance) or distance<0:
            raise ValueError('bad vertical distance')
        if row['minimum'] is None or distance<row['minimum']:
            row['minimum']=distance
        if distance<limit:
            row['blocked'].append(sample)
    if set(required_cores)-stats.keys() or not stats:
        raise ValueError('missing tread samples')
    return stats


def propose(height, original, candidates, max_rise, min_going):
    """Candidates in design preference order, each with measured usable runs."""
    reasons={}
    for name,runs in candidates.items():
        try:
            answer=choose_rises(height,original,runs,max_rise,min_going)
        except ValueError as exc:
            reasons[name]=str(exc)
            continue
        return dict(layout=name,rejected=reasons,**answer)
    raise ValueError(("no admissible plan",reasons))
