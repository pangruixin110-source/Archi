"""Generate Rhino 8 room solids and measured CSV from a verified program."""
import sys,json,math,itertools,csv
from pathlib import Path
from collections import defaultdict
import rhino3dm as r

def check(ok,msg):
    if not ok: raise ValueError(msg)

def run(src,dest,mode):
    check(mode in ('atlas','layout'),'mode')
    data=json.loads(Path(src).read_text(encoding='utf-8-sig'))
    rows=data['rooms']
    check(rows and len(set(a['id'] for a in rows))==len(rows),'清单为空或编号重复')
    targets=data['targets']
    check('总量' in targets,'缺少总量控制')
    errors=[]
    for a in rows:
        check(all(str(a[k]).strip() for k in ('id','n','c','source')) and a['groups'],a['id']+' 缺少依据或分组')
        check(all(isinstance(a[k],(float,int)) and math.isfinite(a[k]) and a[k]>0 for k in ('w','d','h','a')),a['id']+' 尺寸无效')
        check(len(set(a['groups']))==len(a['groups']) and '总量' not in a['groups'],a['id']+' 重复分组')
        if mode=='layout':
            check(all(math.isfinite(a[k]) for k in 'xyz'),a['id']+' 坐标无效')
    rows=sorted(rows,key=lambda a:(a['c'],a['n'],a['id'])) if mode=='atlas' else rows
    x=y=depth=0
    last=None
    for a in rows:
        if mode=='atlas':
            if x and (last!=a['c'] or x+a['w']>160):
                x=0
                y+=depth+5
                depth=0
            a.update(x=x,y=y,z=0)
            last=a['c']
            x+=a['w']+1.5
            depth=max(depth,a['d'])
        if abs(a['w']*a['d']-a['a'])>.005: errors.append(a['id']+' 尺寸与面积不符')
    for a,b in itertools.combinations(rows,2):
        if all(min(a[j]+a[t],b[j]+b[t])-max(a[j],b[j])>1e-6 for j,t in zip('xyz','wdh')):
            errors.append(a['id']+' 与 '+b['id']+' 相交')
    for rule in data.get('counts',[]):
        n=sum(all(a[k]==v for k,v in rule['where'].items()) for a in rows)
        if n<rule.get('min',0) or n>rule.get('max',math.inf):errors.append(str(rule)+' 实际数量 '+str(n))
    out=Path(dest)
    out.mkdir(parents=True,exist_ok=False)
    m=r.File3dm()
    m.Settings.ModelUnitSystem=r.UnitSystem.Meters
    m.Settings.ModelAbsoluteTolerance=.0001
    layers={}
    for a in rows:
        label=a['c'] if mode=='atlas' else str(a['k'])+'F '+a['c']
        if label not in layers:
            l=r.Layer()
            l.Name=label
            l.Color=tuple(bytes.fromhex(data['colors'][a['c']]))+(255,)
            m.Layers.Add(l)
            layers[label]=list(m.Layers)[-1].Index
        attr=r.ObjectAttributes()
        attr.Name=a['id']+' '+a['n']
        attr.LayerIndex=layers[label]
        for key,value in a.items():attr.SetUserString(key,str(value))
        p=r.Point3d(a['x'],a['y'],a['z'])
        q=r.Point3d(p.X+a['w'],p.Y+a['d'],p.Z+a['h'])
        m.Objects.AddBrep(r.Brep.CreateFromBox(r.BoundingBox(p,q)),attr)
    path=out/'draft.3dm'
    check(m.Write(str(path),8),'写入失败')
    m=r.File3dm.Read(str(path))
    check(m and m.ArchiveVersion==80 and m.Settings.ModelUnitSystem==r.UnitSystem.Meters,'版本或单位错误')
    lookup={a['id']:a for a in rows}
    sums=defaultdict(float)
    with (out/'rooms.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('编号 功能 楼层 分类 宽 深 高 目标㎡ 实测㎡ 来源 X Y Z'.split())
        for obj in m.Objects:
            a=lookup.pop(obj.Attributes.GetUserString('id'))
            g=obj.Geometry
            check(g.IsValid and g.IsSolid,a['id']+' 非有效闭合体')
            b=g.GetBoundingBox(True)
            dims=[getattr(b.Max,t)-getattr(b.Min,t) for t in 'XYZ']
            check(all(abs(a[t]-d)<1e-6 for t,d in zip('wdh',dims)),a['id']+' 尺寸回读异常')
            area=dims[0]*dims[1]
            for k in ['总量']+a['groups']:sums[k]+=area
            w.writerow([a[t] for t in ('id','n','k','c','w','d','h','a')]+[round(area,6),a['source'],a['x'],a['y'],a['z']])
    check(not lookup,'丢失编号')
    for k,v in targets.items():
        if k not in sums or abs(sums[k]-v)>.005:errors.append(f'{k} 控制 {v} 实测 {sums[k]:.5f}')
    report={'count':len(rows),'targets':targets,'measured':{k:round(v,6) for k,v in sums.items()},'errors':errors}
    (out/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(len(rows),round(sums['总量'],4),errors[:3])
    if errors:raise SystemExit(1)
    path.rename(out/(mode+'.3dm'))

if __name__=='__main__':
    run(*sys.argv[1:])
