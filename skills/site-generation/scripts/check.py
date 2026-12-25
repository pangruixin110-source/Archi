"""Read-only acceptance checks for site-generation layer conventions."""
import argparse
import json
from pathlib import Path
import numpy as np
import rhino3dm as r
import shapely as sh
from shapely.geometry import Polygon


def top(mesh, bounds):
    xyz = np.asarray(mesh.Vertices.ToFloatArray()).reshape(-1,3)
    tri = xyz[np.asarray(mesh.Faces.ToIntArray(True)).reshape(-1,3)]
    xy = tri[:,:,:2]
    mask = np.linalg.det(xy[:,1:] - xy[:,:1]) > 1e-8
    if bounds:
        mask &= (xy.max(1)>=bounds[:2]).all(1) & (xy.min(1)<=bounds[2:]).all(1)
    return tri[mask]


def planes(tri):
    mat = np.concatenate([tri[:,:,:2],np.ones((*tri.shape[:2],1))],axis=2)
    return sh.polygons(tri[:,:,:2]), np.linalg.solve(mat,tri[:,:,2:])[:,:,0]


def clearance(roads, ground, bounds):
    if not roads or not ground:
        return None
    road, rc = planes(np.concatenate(roads))
    tree = sh.STRtree(road)
    worst = None
    for chunk in ground:
        g, gc = planes(chunk)
        i,j = tree.query(g,predicate='intersects')
        overlap = sh.intersection(g[i],road[j])
        if bounds:
            overlap = sh.intersection(overlap,sh.box(*bounds))
        xy,k = sh.get_coordinates(overlap,return_index=True)
        if not len(k):
            continue
        dz = ((rc[j[k]]-gc[i[k]])*np.c_[xy,np.ones(len(k))]).sum(1)
        idx = dz.argmin()
        if worst is None or dz[idx] < worst['gap_m']:
            worst = dict(gap_m=float(dz[idx]),xy=xy[idx].tolist())
    return worst


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    ap.add_argument('--area',type=float)
    ap.add_argument('--corners',type=int)
    ap.add_argument('--textures',action='store_true')
    ap.add_argument('--bounds',type=float,nargs=4)
    ap.add_argument('--gap',type=float)
    a=ap.parse_args()
    doc=r.File3dm.Read(str(a.file))
    if doc is None:
        raise ValueError('Cannot read 3DM')
    errors=[]
    report=dict(objects=len(doc.Objects),units=str(doc.Settings.ModelUnitSystem))
    if not len(doc.Objects) or doc.Settings.ModelUnitSystem!=r.UnitSystem.Meters:
        errors.append('empty or wrong units')
    files={Path(x.Filename).name for x in doc.EmbeddedFiles if x.ToByteArray()}
    roads,ground,lines,tex=[],[],[],set()
    for o in doc.Objects:
        g,att=o.Geometry,o.Attributes
        key=doc.Layers.FindIndex(att.LayerIndex).Name.split()[0]
        if not g.IsValid:
            errors.append('invalid '+str(att.ObjectId))
        if key=='01' and isinstance(g,r.Curve):
            lines.append(g)
        if not isinstance(g,r.Mesh):
            continue
        if not g.IsSolid:
            errors.append('open mesh '+str(att.ObjectId))
        if a.textures:
            mat=doc.Materials.FindIndex(att.MaterialIndex)
            t=mat.GetBitmapTexture() if mat else None
            uv=np.asarray(g.TextureCoordinates.ToFloatArray())
            if (not t or not t.Enabled or not t.FileName or
                att.MaterialSource!=r.ObjectMaterialSource.MaterialFromObject or
                uv.size!=2*len(g.Vertices) or not np.isfinite(uv).all() or
                (Path(t.FileName).name not in files and not (a.file.parent/Path(t.FileName).name).is_file())):
                errors.append('texture '+str(att.ObjectId))
            else:
                tex.add(t.FileName)
        if a.gap is not None and key in ('20','21','22','23','24','40','41'):
            tri=top(g,a.bounds)
            if len(tri):
                (ground if key in ('40','41') else roads).append(tri)
    if a.textures:
        report['textures']=len(tex)
        if not tex:
            errors.append('no textured meshes')
    if a.area is not None or a.corners is not None:
        if len(lines)!=1 or not lines[0].IsClosed or not lines[0].IsPolyline():
            errors.append('expected one closed polyline on 01')
        else:
            p=Polygon([(v.X,v.Y) for v in lines[0].TryGetPolyline()[1]])
            report.update(area_m2=p.area,corners=len(p.exterior.coords)-1)
            if not p.is_valid or (a.area is not None and abs(p.area-a.area)>.005):
                errors.append('invalid boundary or area mismatch')
            if a.corners is not None and report['corners']!=a.corners:
                errors.append('corner count mismatch')
    if a.gap is not None:
        worst=clearance(roads,ground,a.bounds)
        report.update(worst=worst,bounds=a.bounds)
        if worst is None or worst['gap_m']<a.gap-1e-5:
            errors.append('no overlaps tested or insufficient clearance')
    report.update(error_count=len(errors),errors=errors[:10])
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(int(bool(errors)))


if __name__=='__main__':
    main()
