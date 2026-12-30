"""Landing contact and bounded circulation search. Units mm."""
from math import isfinite
from .coordination import outline

def seated(run,count,rise,depth=300,lip=1):
    """Truncate the sloping underside at the support plane, retaining a horizontal seat."""
    if not all(isfinite(x) and x>0 for x in (run,count,rise,depth,lip)) or count*rise<=depth:
        raise ValueError('invalid seat')
    p=outline(run,count,rise,depth,lip)
    return [(0,0),*p[1:-1],(run*depth/(count*rise),0),(0,0)]

def route(x,y,turn,exit_x,width,depth):
    from shapely import box
    if width<=0 or depth<=0 or turn>=y or exit_x<=x:raise ValueError('bad access')
    r=width/2
    return box(x-r,min(y-depth,turn-r),x+r,y).union(box(x,turn-r,exit_x,turn+r))

def candidates(x,y,shifts,turns,exit_x,walls,protected,floor,width=1100,depth=1200):
    from shapely import box
    rows=[]
    for shift in shifts:
        for turn in turns:
            zone=route(x+shift,y,turn,exit_x,width,depth)
            tool=zone.buffer(15,join_style=2)
            lost=zone.difference(floor).area
            risk=tool.intersection(protected).area
            cut=walls.intersection(tool).area
            rows.append(dict(shift=shift,turn=turn,cut=cut,unsupported=lost,protected=risk,
                             feasible=lost<1 and risk<.01,
                             score=cut+abs(shift)*100+abs(y-turn)*5))
    return sorted(rows,key=lambda r:(not r['feasible'],r['score']))

def select(rows,verify):
    log=[]
    for row in rows:
        if not row['feasible']:continue
        errors=list(verify(row))
        log.append(dict(candidate=row,errors=errors))
        if not errors:return row,log
    return None,log

def trace(nodes,edges,start,anchors):
    """Find measured paths only. Nearest objects are not support edges."""
    if start not in nodes:raise ValueError('missing start')
    queue=[[start]];seen={start}
    for path in queue:
        if path[-1] in anchors:return path
        for a,b,contact in edges:
            if a==path[-1] and b in nodes and b not in seen and isfinite(contact) and contact>0:
                queue.append(path+[b]);seen.add(b)
    return None

def fit_band(original,base,obstacles,min_width,margin,maximum):
    """Longest clear lateral interval with confirmed seat and column limits."""
    from shapely import LineString
    lo,hi=original
    if not (hi>lo and maximum>=min_width>0 and margin>=0):raise ValueError('invalid width')
    line=LineString([(0,lo),(0,hi)]).intersection(LineString([(0,base[0]),(0,base[1])]))
    for a,b in obstacles:line=line.difference(LineString([(0,a),(0,b)]))
    parts=[p for p in getattr(line,'geoms',[line]) if p.length>=min_width+margin*2]
    if not parts:raise ValueError('unsupported run')
    span=max(parts,key=lambda x:x.length)
    return (span.bounds[1]+span.bounds[3])/2,min(maximum,span.length-margin*2)

def retry(rows,build,measure,limit=10):
    """Run in independent staged copies. Never treat missing QA as success."""
    if limit<1:raise ValueError('invalid trial limit')
    attempts=[]
    for candidate in rows:
        if len(attempts)>=limit:break
        model=build(candidate)
        report=measure(model)
        required=('access','clearance','seats','overlap','identity')
        failures=[k for k in required if report.get(k) is not True]
        attempts.append(dict(candidate=candidate,failed=failures))
        if not failures:return model,attempts
    return None,attempts

def flight_options(start_x,original_width,shift_options,overhead_edge,door_edge,
                   minimum_width=1200,edge_gap=1,half_route=550,buffer=15):
    if minimum_width<=0 or edge_gap<0 or half_route<=0 or buffer<0:
        raise ValueError('invalid envelope')
    choices=[]
    for w in range(int(original_width),minimum_width-1,-10):
        for shift in shift_options:
            x=start_x+shift
            if x+half_route+buffer>=door_edge:continue
            gap=x-w/2-overhead_edge
            if gap>=edge_gap:choices.append(dict(shift=shift,width=w,gap=gap))
    return choices

def inset_end(path,index,plan_distance):
    """Return a fresh path with the specified end inset along its original tangent."""
    from math import hypot
    if index not in (0,-1) or len(path)<2 or plan_distance<=0:raise ValueError('invalid end')
    result=[list(p) for p in path]
    a,b=path[index],path[1 if index==0 else -2]
    length=hypot(a[0]-b[0],a[1]-b[1])
    if length<=plan_distance:raise ValueError('inset exceeds run')
    result[index]=[x+(y-x)*plan_distance/length for x,y in zip(a,b)]
    return result

def clear_volume(probes):
    return bool(probes) and all(k in probes and probes[k].get('tested',0)>0 and
        probes[k].get('hits')==[] for k in ('2F','3F'))
