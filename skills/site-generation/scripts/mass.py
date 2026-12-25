"""Build capped planar extrusions from projected, local metre coordinates."""
import argparse
import json
from pathlib import Path
import numpy as np
import rhino3dm as r
import shapely as sh
from shapely.geometry import shape


def solid(poly, base, height):
    triangles = sh.get_parts(sh.constrained_delaunay_triangles(poly))
    coords = sh.get_coordinates(triangles).reshape(-1, 4, 2)[:, :3].copy()
    neg = ~sh.is_ccw(sh.get_exterior_ring(triangles))
    coords[neg] = coords[neg, ::-1]
    xy, ids = np.unique(coords.reshape(-1, 2), axis=0, return_inverse=True)
    mesh = r.Mesh()
    mesh.Vertices.UseDoublePrecisionVertices = True
    n = len(xy)
    for z in (base + height, base):
        for x, y in xy:
            mesh.Vertices.Add(x, y, z)
    edges = set()
    for a, b, c in ids.reshape(-1, 3).tolist():
        mesh.Faces.AddFace(a, b, c)
        mesh.Faces.AddFace(c+n, b+n, a+n)
        for i, j in ((a,b),(b,c),(c,a)):
            if (j,i) in edges:
                edges.remove((j,i))
            else:
                edges.add((i,j))
    for i,j in sorted(edges):
        mesh.Faces.AddFace(j,i,i+n,j+n)
    mesh.Normals.ComputeNormals()
    if not mesh.IsValid or not mesh.IsSolid:
        raise ValueError('Invalid extrusion')
    return mesh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path)
    ap.add_argument('output', type=Path)
    a = ap.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    src = json.loads(a.source.read_text(encoding='utf8'))
    if src.get('units') != 'local_m' or not src.get('features'):
        raise ValueError('Expected local_m and nonempty features')
    doc = r.File3dm()
    doc.Settings.ModelUnitSystem = r.UnitSystem.Meters
    doc.Settings.ModelAbsoluteTolerance = .001
    layers = {}
    for feature in src['features']:
        props = feature['properties']
        z, h = float(props['base']), float(props['height'])
        geo = shape(feature['geometry'])
        if (not geo.is_valid or geo.is_empty or geo.has_z or
            geo.geom_type not in ('Polygon','MultiPolygon') or
            not np.isfinite([z,h]).all() or h <= 0):
            raise ValueError(props)
        name = props['layer']
        if name not in layers:
            layer = r.Layer()
            layer.Name = name
            doc.Layers.Add(layer)
            layers[name] = list(doc.Layers)[-1].Index
        att = r.ObjectAttributes()
        att.LayerIndex = layers[name]
        att.Name = props['name']
        att.SetUserString('source',props['source'])
        for p in sh.get_parts(geo):
            doc.Objects.AddMesh(solid(p,z,h),att)
    if not doc.Write(str(a.output),8):
        raise IOError(a.output)
    check = r.File3dm.Read(str(a.output))
    if len(check.Objects)!=len(doc.Objects) or not all(o.Geometry.IsSolid for o in check.Objects):
        raise ValueError('Readback failed')
    print(len(check.Objects),'solids')


if __name__ == '__main__':
    main()
