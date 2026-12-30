"""V1.3. Model units m. Read-only history and separate release evidence."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib, json, datetime, re
import rhino3dm as rh
import pymupdf as fitz
from .packing import Room, pack

def digest(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def resolve(tree,*keys):
    return resolve(tree[keys[0]],*keys[1:]) if keys else tree

def arrange(tree, region, specs):
    """Each path identifies a comparable, applicable projection constraint."""
    rooms=[]
    for uid,s in specs.items():
        refs=[resolve(tree,*p) for p in s['sources']]
        if not refs or any(r['unit']!='m²' or r['basis']!='projection' for r in refs):
            raise ValueError((uid,'须先核对单位、来源及面积口径'))
        lo=max(r.get('fixed',r.get('min',0)) for r in refs)
        hi=min(r.get('fixed',r.get('max',float('inf'))) for r in refs)
        if lo>hi: raise ValueError((uid,lo,hi,s['sources']))
        sizes=[s['base']]+(s.get('alternatives',[]) if s.get('editable') else [])
        rooms.append(Room(uid,tuple(sizes),lo,hi,s.get('ratio',float('inf'))))
    stats=Counter()
    result,rest=pack(region,rooms,stats,ordered=True)
    changes={}
    for uid,g in result.items():
        x,y,X,Y=g.bounds
        size=[round(X-x,6),round(Y-y,6)]
        if size!=list(specs[uid]['base']):
            changes[uid]=dict(before=specs[uid]['base'],after=size,unit='m',
                              reason='同排剩余空间回溯',related=list(specs),sources=specs[uid]['sources'])
    return result,rest,changes,dict(stats)

def inspect(path,levels,tol=.005,level_map=None):
    m=rh.File3dm.Read(str(path))
    if not m or m.Settings.ModelUnitSystem!=rh.UnitSystem.Meters:
        raise ValueError('需要米制 3dm')
    rows={}; ids=defaultdict(list); flags=[]
    for o in m.Objects:
        a=o.Attributes; g=o.Geometry; layer=m.Layers[a.LayerIndex]
        b=g.GetBoundingBox(True)
        xyz=lambda p:tuple(round(v,5) for v in (p.X,p.Y,p.Z))
        z=b.Min.Z
        table=level_map(layer.Name,a) if level_map else levels
        matches=[k for k,v in table.items() if abs(z-v)<=tol]
        floor=matches[0] if len(matches)==1 else None
        key=str(a.ObjectId); code=a.GetUserString('校核编号')
        if key in rows: raise ValueError(key)
        if code: ids[code].append(key)
        mark=re.search(r'(\d+)F',layer.Name)
        if table and mark and (floor is None or int(mark[1])!=int(floor)):
            flags.append((key,layer.Name,z,floor))
        # Curve samples supplement control vertices. Exact verification uses project polygons.
        edges=g.Edges if isinstance(g,rh.Brep) else [g] if isinstance(g,rh.Curve) else []
        points=[xyz(e.PointAt(e.Domain.T0+t*(e.Domain.T1-e.Domain.T0))) for e in edges for t in (0,.25,.5,.75,1)]
        if isinstance(g,rh.Mesh): points=[xyz(v) for v in g.Vertices]
        rows[key]=dict(code=code,name=a.Name,layer=layer.Name,visible=a.Visible and layer.IsVisible,
                       floor=floor,lo=xyz(b.Min),hi=xyz(b.Max),samples=sorted(points))
    return rows,dict(duplicates={k:v for k,v in ids.items() if len(v)>1},level_review=flags)

def diff(before,after):
    out={}
    for k in sorted(before.keys()|after.keys()):
        a=before.get(k); b=after.get(k)
        if a==b: continue
        if not a or not b: reason='新增' if b else '移除'
        else:
            span=lambda r:tuple(round(y-x,4) for x,y in zip(r['lo'],r['hi']))
            if span(a)!=span(b):reason='尺寸改变'
            elif a['lo']!=b['lo']:reason='位置改变'
            elif a['samples']!=b['samples']:reason='形状改变'
            else:reason='属性改变'
        out[k]=dict(reason=reason,before=a,after=b)
    return out

def protect(changes,allowed):
    bad=[k for k,d in changes.items() if any(v and not allowed(v) for v in (d['before'],d['after']))]
    if bad: raise ValueError(('超出授权范围',bad))

def booklet(path,version,axes_by_page):
    with fitz.open(path) as doc:
        for page,axes in axes_by_page.items():
            content=doc[int(page)-1].get_text()
            missing=[x for x in [version,*axes] if x not in content]
            if missing: raise ValueError((page,missing))
        return len(doc)

def record(target,version,inputs,outputs,checks,delivery=None):
    info=lambda files:{str(p):digest(p) for p in files}
    entry=dict(version=version,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
               inputs=info(inputs),outputs=info(outputs),checks=checks,delivery=delivery)
    with Path(target).open('x',encoding='utf8') as f:
        json.dump(entry,f,ensure_ascii=False,indent=2)
