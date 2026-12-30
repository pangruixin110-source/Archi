"""Dependency graph and reversible storey-change plans. Coordinates in millimetres."""
from collections import defaultdict
from graphlib import TopologicalSorter
from math import isfinite


class Graph:
    def __init__(self):
        self.parents = {}
        self.roles = {}

    def add(self, key, role, *parents):
        if key in self.parents:
            raise ValueError("duplicate node " + key)
        self.parents[key] = list(dict.fromkeys(parents))
        self.roles[key] = role

    def order(self):
        unknown = {p for ps in self.parents.values() for p in ps} - self.parents.keys()
        if unknown:
            raise ValueError("missing dependencies " + str(unknown))
        return tuple(TopologicalSorter(self.parents).static_order())

    def affected(self, roots):
        touched = set(roots)
        if not touched <= self.parents.keys():
            raise ValueError("unknown root")
        for key in self.order():
            if touched.intersection(self.parents[key]):
                touched.add(key)
        return touched


def stack_from_slabs(records, layer, floors, tolerance=.1):
    """Use actual slab tops, not legacy FloorHeight tags. Reject ambiguous datums."""
    values = {}
    for floor in floors:
        zs = [o['b'][1][2] for o in records.values() if not o['definition']
              and o['l']==layer and o['u'].get('AIFloor')==floor]
        if not zs or max(zs)-min(zs)>tolerance:
            raise ValueError("missing or split datum "+floor)
        if values and max(zs)<=max(values.values()):
            raise ValueError("non-increasing levels")
        values[floor]=round(max(zs),6)
    return values


def affine(low, high, dlow, dhigh):
    if not all(isfinite(v) for v in (low,high,dlow,dhigh)):
        raise ValueError("non-finite anchor")
    if dlow == dhigh:
        return (1., dlow)
    if high <= low or high+dhigh <= low+dlow:
        raise ValueError("inverted span")
    scale=1+(dhigh-dlow)/(high-low)
    return scale,dlow+low*(1-scale)


def stair_constraints(records, low, high, tolerance=.02):
    """Validate each stair core with the union of its actual vertex elevations."""
    groups=defaultdict(list)
    for uid,o in records.items():
        if o['u'].get('StairCore'):
            groups[o['u']['StairCore']].append(o)
    result={}
    for core,rows in groups.items():
        ticks={z for o in rows for z in o.get('steps',[])}
        counts={int(o['u'].get('StairRiserCount',0)) for o in rows}
        n=next(iter(counts))
        if len(counts)!=1 or n<=0 or not ticks:
            raise ValueError("ambiguous riser count "+core)
        rise=(high-low)/n
        errors=[min(abs(z-(low+i*rise)) for z in ticks) for i in range(1,n+1)]
        if max(errors)>tolerance:
            raise ValueError("unconfirmed steps "+core)
        result[core]=dict(count=n,rise=rise,objects=len(rows),max_error=max(errors))
    return result


def compile_graph(records, stacks, target, upper, delta, bindings):
    """bindings[guid]: stack, floor, mode, optional anchors/assembly/depends."""
    if not isfinite(delta) or not delta:
        raise ValueError("invalid displacement")
    graph=Graph()
    graph.add('static','protected')
    graph.add('change','height')
    shifts={'static':0,'change':delta}
    for name,levels in stacks.items():
        previous=None
        for floor,z in levels.items():
            key=name+'/'+floor
            base=previous or 'static'
            if floor==upper:
                if previous!=name+'/'+target or levels[target]>=z+delta:
                    raise ValueError('inconsistent level stack')
                graph.add(key,'datum',base,'change')
                shifts[key]=delta
            else:
                graph.add(key,'datum',base)
                shifts[key]=shifts[base]
            previous=key
        if upper not in levels:
            raise ValueError('missing upper floor')
    if bindings.keys()-records.keys():
        raise ValueError('orphan binding')
    jobs={}
    for uid,record in records.items():
        b=bindings.get(uid)
        if b is None:
            graph.add(uid,'definition' if record['definition'] else 'fixed','static')
            continue
        if record['definition']:
            raise ValueError('definition write')
        base=b['stack']+'/'+b['floor']
        mode=b['mode']
        if mode not in ('shift','span','part','rebuild','metadata'):
            raise ValueError(mode)
        anchors=[base]
        if mode!='shift':
            anchors.append(b['stack']+'/'+upper)
        parent=b.get('assembly')
        if parent:
            group='assembly/'+parent
            if group not in graph.parents:
                graph.add(group,'assembly',*anchors)
            elif graph.parents[group]!=list(dict.fromkeys(anchors)):
                raise ValueError('assembly datum conflict')
            anchors=[group]
        graph.add(uid,mode,*anchors,*b.get('depends',[]))
        if mode=='shift':
            scale,offset=1.,shifts[base]
        elif mode=='span' and 'anchor_shifts' in b:
            scale,offset=affine(*b['anchors'],*(delta*r for r in b['anchor_shifts']))
        elif mode in ('span','part'):
            lo,hi=b['anchors']
            scale,offset=affine(lo,hi,shifts[base],delta)
            if mode=='part':
                offset+=(scale-1)*record['b'][0][2]
                scale=1.
        else:
            scale,offset=1.,0.
        jobs[uid]=dict(b,scale=scale,offset=offset)
    affected=graph.affected(['change'])
    return dict(delta=delta,stacks=stacks,shifts=shifts,parents=graph.parents,roles=graph.roles,
                jobs={k:jobs[k] for k in graph.order() if k in jobs and k in affected})


def match_bays(records, targets, profiles, tol=.002):
    """Rebind rebuilt solids by footprint bounds; refuse ambiguous or reused parts."""
    chosen={}
    for uid in targets:
        b=records[uid]['b']
        candidates=[i for i,bb in enumerate(profiles) if all(
            abs(bb[n][j]-b[n][j])<=tol for n in (0,1) for j in (0,1))]
        if len(candidates)!=1 or candidates[0] in chosen.values():
            raise ValueError("ambiguous replacement "+uid)
        chosen[uid]=candidates[0]
    return chosen


def check_motion(graph,before,after,tol=.01):
    """Compare both measured corners. Replacement shapes require section QA as well."""
    if before.keys()!=after.keys() or before.keys()!=graph["jobs"].keys():
        raise ValueError("incomplete motion inventory")
    errors={}
    for uid,job in graph['jobs'].items():
        predicted=[]
        for i,(x,y,z) in enumerate(before[uid]):
            if job["mode"]=="rebuild":
                z+=graph["delta"] if i else 0
            else:
                z=z*job["scale"]+job["offset"]
            predicted.append((x,y,z))
        differences=[abs(expected-actual) for i in (0,1)
                     for expected,actual in zip(predicted[i],after[uid][i])]
        if len(differences)!=6 or not all(isfinite(v) and v<=tol for v in differences):
            errors[uid]=differences
    return errors


def section_contacts(slab, walls, columns, grid=.001):
    """Closed millimetre XY section loops with nested holes; no bbox substitution."""
    from shapely import Polygon, make_valid, set_precision, unary_union
    def region(rings):
        shape=Polygon()
        for ring in rings:
            if len(ring)<4 or any(abs(a-b)>grid for a,b in zip(ring[0],ring[-1])):
                raise ValueError("unclosed section")
            shape=shape.symmetric_difference(set_precision(make_valid(Polygon(ring)),grid))
        return shape
    plane=region(slab)
    if plane.is_empty:
        raise ValueError("empty slab")
    cuts={k:region(v).intersection(plane) for k,v in walls.items()}
    result={}
    for k,r in columns.items():
        shape=region(r)
        if shape.is_empty:
            raise ValueError("empty column")
        result[k]=dict(contact_mm2=shape.intersection(plane).area,gap_mm=shape.distance(plane))
    return dict(columns=result,wall_area_mm2=unary_union(list(cuts.values())).area,
                wall_hits={k:v.area for k,v in cuts.items() if v.area>grid**2})
