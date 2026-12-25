"""Meter-based screening for a two-bend track and 3 gates on a straight north edge."""
from pathlib import Path
import json,sys,math
from itertools import combinations
from shapely.geometry import Polygon,LineString,box,mapping
from shapely.affinity import affine_transform
from shapely.ops import unary_union
def check(d,case):
    site,ctrl=Polygon(d['site']),Polygon(d['control'])
    assert site.is_valid and ctrl.is_valid and site.buffer(1e-6).covers(ctrl)
    t=d['track'];x,y,angle,side=case['pose']
    assert side in (-1,1) and case['mode'] in ('control','relaxed')
    a=math.radians(angle);c,s=math.cos(a),math.sin(a)
    def place(g):return affine_transform(g,[c,-side*s,s,side*c,x,y])
    radius=t['radius'];length=t['lap']/2-math.pi*(radius+t['measure_offset'])
    assert length>0 and t['lane']>0 and d['safety']>0 and d['clearance']>=0
    axis=LineString([(-length/2,0),(length/2,0)])
    oval=axis.buffer(radius+t['oval_lanes']*t['lane'],resolution=128)
    half=(t['sprint']+t['before']+t['after'])/2
    straight=box(-half,radius,half,radius+t['straight_lanes']*t['lane'])
    gross=place(oval.union(straight));safe=gross.buffer(d['safety'],resolution=64)
    lim=ctrl if case['mode']=='control' else site.buffer(-d['relaxation'],join_style=2)
    exclusions=[Polygon(v) for v in d.get('exclusions',[])]
    lim=lim.difference(unary_union(exclusions))
    zone=safe.buffer(d['clearance'],resolution=64)
    fields=ctrl.difference(unary_union(exclusions))
    loss=fields.intersection(zone);left=fields.difference(zone)
    assert left.is_valid and abs(fields.area-loss.area-left.area)<1e-5
    geoms={'site':site,'building_control':ctrl,'track_limit':lim,'track':gross,'safety':safe,
           'from_lane':gross.buffer(d['clearance'],resolution=64),'from_safety':zone,
           'affected':loss,'candidate':left}
    def pieces(g):
        if g.is_empty:return []
        if g.geom_type=='Polygon':return [g]
        return [p for k in getattr(g,'geoms',[]) for p in pieces(k)]
    parts=sorted([k.area for k in pieces(left)],reverse=True)
    stats=dict(id=case['id'],fits=lim.covers(safe),outside=round(safe.difference(lim).area,4),
               redline_gap=round(site.boundary.distance(safe),3),base=round(fields.area,3),
               lost=round(loss.area,3),remaining=round(left.area,3),pieces=[round(k,3) for k in parts],
               from_lane_remaining=round(fields.difference(geoms['from_lane']).area,3))
    if 'gates' in case:
        centers=case['gates'];widths=d['gate_widths']
        assert len(centers)==len(widths)==3 and min(widths)>0
        boxes=[box(q-w/2,0,q+w/2,d['gate_depth']) for q,w in zip(centers,widths)]
        a,b,pc,cc=d['gate_limits'];ok=True;gaps=[]
        for i,k in enumerate(boxes):
            geoms[['garage','pedestrian','service'][i]]=k
            ok &= site.buffer(1e-6).covers(k) and safe.disjoint(k) and all(k.disjoint(r) for r in exclusions)
            if i!=1:
                ok &= k.bounds[0]>=a and k.bounds[2]<=d['frontage']-b
                ok &= all(k.bounds[2]<lo or k.bounds[0]>hi for lo,hi in d.get('banned',[]))
        for i,j in combinations(range(3),2):
            gap=abs(centers[i]-centers[j])-(widths[i]+widths[j])/2
            gaps.append(round(gap,3));ok &= gap>=(pc if 1 in (i,j) else cc)
        stats.update(gate_screen=bool(ok),gate_gaps=gaps)
    if 'underground' in case:
        limits=d['areas']
        groups=case['underground']
        items=[box(*v) for k in ('main','equipment') for v in groups[k]]
        main,eq=[unary_union([box(*v) for v in groups[k]]) for k in ('main','equipment')]
        full=main.union(eq)
        overlap=sum(v.area for v in items)-full.area
        eps=1e-6
        edges=list(site.exterior.coords)
        south=unary_union([LineString(edges[i:i+2]) for i in limits['south_edge_indices']])
        area_ok=(abs(main.area-limits['main'])<eps and abs(eq.area-limits['equipment'])<eps
                 and abs(overlap)<eps and main.area>0 and eq.area>0)
        fits=(full.is_valid and full.geom_type=='Polygon' and site.covers(full)
              and site.boundary.distance(full)+eps>=limits['setback'])
        total=sum(limits['above'])+full.area
        stats['underground']=dict(main=round(main.area,5),equipment=round(eq.area,5),
            total=round(full.area,5),overlap=round(overlap,5),area_ok=area_ok,fits=fits,
            redline_gap=round(full.distance(site.boundary),3),south_gap=round(full.distance(south),3),
            safety_gap=round(full.distance(safe),3),project_total=round(total,5),
            brief_delta=round(total-limits['brief_total'],5))
        geoms.update(underground_main=main,equipment=eq,underground_total=full)
    return stats,geoms
if __name__=='__main__':
    d=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
    rows=[]
    for idx,case in enumerate(d['cases'],1):
        stats,shapes=check(d,case);rows.append(stats)
        (out/f'{idx:02d}.json').write_text(json.dumps({name:mapping(g) for name,g in shapes.items()}))
    (out/'summary.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    for row in rows:print(row['id'],row['fits'],row.get('gate_screen'),row['remaining'],row['pieces'])

    selected=set(d.get('finalists',[]))
    failed=bool(selected-{r['id'] for r in rows if 'underground' in r})
    for row in rows:
        if 'underground' in row:
            u=row['underground']
            print(row['id'],u)
            failed |= not (u['fits'] and u['area_ok'])
            if u['brief_delta']:print('REVIEW: project total differs from brief',u['brief_delta'])
    if failed:sys.exit('Check missing finalists, footprint, overlapping areas or setback')
