"""Stair envelope search and preliminary load handoff. Millimetres unless noted."""
from math import ceil,isfinite
from itertools import product

def compare(height,length,width,flight=1240,pad=1240,space=120,going=260):
    if not all(isfinite(x) and x>0 for x in (height,length,width,flight,pad,space,going)):
        raise ValueError("invalid dimensions")
    n=ceil(height/150)
    rows=[]
    for lanes in (2,3,4):
        for counts in product(range(3,19),repeat=lanes):
            if sum(counts)!=n:continue
            spans=[(k-1)*going+1 for k in counts]
            required=max(s+pad*(1 if i in (0,lanes-1) else 2) for i,s in enumerate(spans))
            across=lanes*flight+(lanes-1)*space
            for mode in (['parallel','offset'] if lanes==3 else ['parallel']):
                if mode=='parallel' and abs(counts[0]-counts[-1])>1:continue
                envelope=required if mode=='offset' else max(required,abs(spans[0]-spans[-1])+min(spans)+pad)
                dx=max(0,envelope-length);dy=max(0,across-width)
                rows.append(dict(mode=mode,counts=counts,required=[envelope,across],
                                 expansion=[dx,dy],score=dx+dy*2+abs(counts[0]-counts[-1])))
    best={}
    for row in sorted(rows,key=lambda v:v['score']):
        best.setdefault(str(len(row['counts']))+'-'+row['mode'],row)
    return sorted(best.values(),key=lambda x:x['score'])

def check(counts,rise,goings,widths,platform,turn=True,people=None,rate=None,*,inset=50):
    if not counts or len(counts)!=len(goings) or len(counts)!=len(widths):raise ValueError('missing run')
    if not all(isfinite(x) and x>0 for x in [rise,platform,*widths,*goings]):raise ValueError('invalid stair')
    clear=min(widths)-2*inset
    return dict(steps=all(3<=x<=18 for x in counts) and rise<=150 and min(goings)>=260-1e-6,
                rail_axis_width=clear,baseline_width=clear>=1100,
                landing=platform>=max(1200,max(widths)-2*inset if turn else 0)-.01,
                capacity=None if people is None or rate is None else clear>=people*rate,
                fire_separation=None,travel_distance=None)

def portal(wall,access,protected):
    """Return retained wall and proposed opening. Preserve protected zones."""
    if access.intersection(protected).area>.01:raise ValueError('protected access')
    return wall.difference(access),wall.intersection(access)

def beam(span_mm,ends,line_load=None):
    if not isfinite(span_mm) or span_mm<=0 or len(ends)!=2:raise ValueError('invalid span')
    out=dict(span_mm=span_mm,supports=ends,status='review',moment_kNm=None,reaction_kN=None)
    if line_load is not None:
        if not isfinite(line_load) or line_load<=0:raise ValueError('invalid load')
        if all(ends) and ends[0]!=ends[1]:
            L=span_mm/1000
            out.update(moment_kNm=line_load*L**2/8,reaction_kN=line_load*L/2,status='simple_span_only')
    return out

def staggered(height,depth,width,limit,flight=1200,landing=1200,gap=80,going=260):
    """Three parallel runs with different start and finish positions. Limit is the unobstructed approach."""
    if min(height,depth,width,limit,flight,landing,going)<=0 or gap<0:raise ValueError('bad boundary')
    if 3*flight+2*gap>width:return None
    feasible=[]
    for a,b in product(range(3,19),repeat=2):
        c=ceil(height/150)-a-b
        if not 3<=c<=18:continue
        start=landing+1+(a-1)*going
        turn=landing+1+(b-1)*going
        if start>limit or turn+landing>depth or turn<(c-1)*going+1:continue
        feasible.append((max(a,b,c)-min(a,b,c),turn+landing,start,a,b,c))
    if not feasible:return None
    _,span,start,a,b,c=min(feasible)
    return dict(start=start,turn=span-landing,span=span,counts=[a,b,c])

def split_runs(height,lower,upper,going=260):
    """Prefer balanced runs, keeping arrival and departure inside given limits."""
    n=ceil(height/150)
    pairs=[(i,n-i) for i in range(3,19) if 3<=n-i<=18 and
           (i-1)*going+1<=lower and (n-i-1)*going+1<=upper]
    return min(pairs,key=lambda t:abs(t[0]-t[1])) if pairs else None
