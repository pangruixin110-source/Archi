"""School stair screening in mm. Never approve a fallback as compliant."""
from math import ceil, floor, isfinite
from itertools import product

def layout(height, spans, landing, minimum, straight, rise=150, going=260):
    """Two runs, fixed end axes. Move the landing within the bay in 10 mm steps."""
    if len(spans)!=2 or any(not isfinite(x) or x<=0 for x in (height,*spans,landing,minimum,rise,going)):
        raise ValueError('bad bay')
    best=None
    for step in range(0, floor((landing-minimum)/10)+1):
        shift=step*10/(2 if straight else 1)
        lengths=[x+shift for x in spans]
        for n,m in product(range(3,19),repeat=2):
            if n!=m or height/(n+m)>rise:continue
            g=[(x-1)/(k-1) for x,k in zip(lengths,(n,m))]
            if min(g)<going:continue
            rank=(step,abs(height/(n+m)-145),abs(g[0]-g[1]))
            if best is None or rank<best[0]:
                best=(rank,dict(counts=[n,m],shift=shift,landing=landing-step*10,going=g,rise=height/(n+m)))
        if best:break
    return best[1] if best else None

def screen(rows,platforms,margin=50):
    if not rows or margin<0:raise ValueError('missing samples or invalid margin')
    out={}
    for row in rows:
        c=row['core']
        d=out.setdefault(c,dict(samples=0,low=0,reserve_fail=0,minimum=None))
        d['samples']+=1
        if row['hit'] is None:continue
        h=row['hit'][0]
        if not isfinite(h) or h<0:raise ValueError('invalid ray')
        limit=2000 if row['id'] in platforms else 2200
        d['low']+=int(h<limit)
        d['reserve_fail']+=int(h<limit+margin)
        d['minimum']=min(h,d['minimum'] if d['minimum'] is not None else h)
    return out

def refine(contacts,offsets,step=.025,cap=.1):
    if not contacts or step<=0:raise ValueError('incomplete contacts')
    result=dict(offsets)
    for k,v in contacts.items():
        area=v['contact_mm2']
        if not isfinite(area) or area<0:raise ValueError('invalid contact')
        if area>0:
            result[k]=round(result.get(k,0)+step,6)
            if result[k]>cap:raise ValueError('unresolved overlap '+k)
    return result

def edge_zones(deck,holes,exits,width=150):
    """Derive supported upstand footprints outside cuts. Keep exits open."""
    from shapely import unary_union
    if width<=0 or not holes:raise ValueError('missing edge')
    strips=unary_union(holes).buffer(width,join_style=2).intersection(deck)
    return strips.difference(unary_union(exits))

def guard_height(contacts, datum, target=1200, minimum=1100, gap=10):
    """Limit a guard by the lowest measured contact. Reject undersized results."""
    if not (0<minimum<=target and gap>=0) or not all(isfinite(x) for x in [datum,*contacts]):
        raise ValueError('invalid guard constraints')
    result=min([target]+[floor((z-datum-gap)/10)*10 for z in contacts])
    if result<minimum:raise ValueError('relocate guard')
    return result

def folded_bay(height, length, width, clear=1200, gap=100, landing=1200):
    """Enumerate rectangular switchbacks in both orientations, screening only.
    Optimistic capacity, ignoring walls, doors, handrails and exit alignment.
    """
    if min(height,length,width,clear,landing)<=0 or gap<0:raise ValueError('invalid bay')
    trials=[]
    for axis,(run,cross) in enumerate(((length,width),(width,length))):
        for lanes in range(2,5):
            widths=lanes*clear+(lanes-1)*gap
            spans=[run-landing*(1 if i in (0,lanes-1) else 2) for i in range(lanes)]
            capacity=sum(min(18,1+floor((x-1)/260)) if x>=521 else 0 for x in spans)
            trials.append(dict(axis=axis,lanes=lanes,required_width=widths,capacity=capacity,
                fits=widths<=cross and min(spans)>=521 and capacity>=ceil(height/150)))
    return trials
