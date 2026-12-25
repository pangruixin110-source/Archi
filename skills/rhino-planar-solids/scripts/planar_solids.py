"""RhinoCommon in-memory builders for straight-edged planar solids.
Import inside Rhino. No document writes, layer changes or source-object edits.
"""
import math
import Rhino
G = Rhino.Geometry


def _tolerance(value):
    if not math.isfinite(value) or value <= 0:
        raise ValueError('A finite positive document tolerance is required')


def _ring(points, z, tolerance):
    if len(points) < 4:
        raise ValueError('Ring has fewer than three edges')
    if any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError('Expected finite local XY coordinates')
    ps = [G.Point3d(p[0], p[1], z) for p in points]
    if ps[0].DistanceTo(ps[-1]) > tolerance:
        raise ValueError('Open polygon ring')
    ps[-1] = ps[0]
    if any(a.DistanceTo(b) <= tolerance for a, b in zip(ps, ps[1:])):
        raise ValueError('Zero or sub-tolerance edge; inspect input before rebuilding')
    return G.PolylineCurve(ps)


def _area(brep):
    props = G.AreaMassProperties.Compute(brep, True, False, False, False)
    if props is None or not math.isfinite(props.Area) or props.Area <= 0:
        raise ValueError('Invalid surface area')
    return props.Area


def _ring_area(points):
    # Translate first to avoid cancellation at large project coordinates.
    x0, y0 = points[0]
    return abs(math.fsum((a[0]-x0)*(b[1]-y0)-(b[0]-x0)*(a[1]-y0)
                        for a,b in zip(points, points[1:]))) / 2


def _interior_point(ring, tolerance):
    # Scan between vertex levels; unlike a vertex average, this works for concave rings.
    ys = sorted(set(p[1] for p in ring[:-1]))
    best = None
    for lo, hi in zip(ys, ys[1:]):
        if hi-lo <= tolerance*2:
            continue
        y = (lo+hi)/2
        xs = sorted(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])
                    for a,b in zip(ring,ring[1:])
                    if (a[1] <= y < b[1]) or (b[1] <= y < a[1]))
        if len(xs)%2:
            raise ValueError('Invalid ring scan; inspect self intersections')
        for a,b in zip(xs[::2],xs[1::2]):
            clearance = min((b-a)/2, (hi-lo)/2)
            if clearance > tolerance and (best is None or clearance > best[0]):
                best = (clearance, [(a+b)/2,y])
    if best is None:
        raise ValueError('No reliable interior hole probe at working tolerance')
    return best[1]


def create_planar_cap(polygon, z, tolerance=0.01):
    """Build one straight-edged material face, preserving EACH explicit hole.

    Polygon validity/containment must be checked by the planner. Never accept the
    automatic loop sorter's room-filling islands as another material cap.
    Returns (Brep, area-and-loop audit); no document side effects.
    """
    _tolerance(tolerance)
    if not math.isfinite(z):
        raise ValueError('Invalid cap height')
    curves = [_ring(r, z, tolerance) for r in [polygon['outer']] + polygon.get('holes', [])]
    bs = G.Brep.CreatePlanarBreps(curves[0], tolerance)
    if not bs or len(bs) != 1 or bs[0].Faces.Count != 1:
        raise ValueError('Outer cap must produce exactly one planar face')
    brep = bs[0]
    for curve in curves[1:]:
        if brep.Loops.AddPlanarFaceLoop(0, G.BrepLoopType.Inner, [curve]) is None:
            raise ValueError('Explicit inner loop creation failed')
    brep.Compact()
    if not brep.IsValid or brep.Loops.Count != len(curves):
        raise ValueError('Invalid cap or missing hole loop')
    if sum(l.LoopType == G.BrepLoopType.Inner for l in brep.Loops) != len(curves)-1:
        raise ValueError('Incorrect outer/inner loop types')
    expected = _ring_area(polygon['outer']) - sum(_ring_area(h) for h in polygon.get('holes', []))
    actual = _area(brep)
    if expected <= 0 or abs(actual-expected) > max(tolerance**2, expected*1e-8):
        raise ValueError('Planar cap area differs from outer-minus-inner area')
    for hole in polygon.get('holes', []):
        x,y = _interior_point(hole, tolerance)
        point = G.Point3d(x,y,z)
        ok,u,v = brep.Faces[0].ClosestPoint(point)
        if not ok or brep.Faces[0].IsPointOnFace(u,v) != G.PointFaceRelation.Exterior:
            raise ValueError('A cap fills a required hole')
    return brep, {'expected_area': expected, 'area': actual,
                  'inner_loops': len(curves)-1, 'hole_probes': len(curves)-1}


def audit_air_columns(breps, columns, tolerance=0.01, raise_on_failure=True):
    """Check independent empty columns, including cancelling horizontal membranes.

    columns: [{xy:[world_x,world_y], z0:world_bottom, z1:world_top, id:optional}].
    Scope breps to the component being checked (e.g. walls, not legitimate floors).
    Three interior volume probes plus all horizontal faces in each Z interval.
    """
    _tolerance(tolerance)
    breps = list(breps)
    if not breps:
        raise ValueError('No Breps to inspect')
    faces=[]
    for bi,b in enumerate(breps):
        if not isinstance(b,G.Brep) or not b.IsValid:
            raise ValueError('Expected valid Breps')
        for fi,face in enumerate(b.Faces):
            bb=face.GetBoundingBox(True)
            ok,plane=face.TryGetPlane(tolerance)
            if ok and abs(abs(plane.Normal.Z)-1) < 1e-10:
                faces.append((bi,fi,face,bb,plane.Origin.Z))
    failures=[]; volume_probes=0; face_probes=0
    for ci,column in enumerate(columns):
        x,y=column['xy']; z0,z1=column['z0'],column['z1']
        if not all(math.isfinite(v) for v in [x,y,z0,z1]) or z1-z0 <= 2*tolerance:
            raise ValueError('Invalid air column')
        identity=column.get('id',ci)
        for fraction in [.25,.5,.75]:
            p=G.Point3d(x,y,z0+(z1-z0)*fraction); volume_probes+=1
            if any(b.IsSolid and b.IsPointInside(p,tolerance,True) for b in breps):
                failures.append({'id':identity,'kind':'filled_air','point':[p.X,p.Y,p.Z]})
        for bi,fi,face,bb,z in faces:
            if not(z0-tolerance <= z <= z1+tolerance and
                   bb.Min.X-tolerance <= x <= bb.Max.X+tolerance and
                   bb.Min.Y-tolerance <= y <= bb.Max.Y+tolerance):
                continue
            p=G.Point3d(x,y,z); ok,u,v=face.ClosestPoint(p); face_probes+=1
            if ok and face.PointAt(u,v).DistanceTo(p) <= tolerance:
                relation=face.IsPointOnFace(u,v)
                if relation == G.PointFaceRelation.Interior:
                    failures.append({'id':identity,'kind':'horizontal_membrane',
                                     'brep':bi,'face':fi,'point':[x,y,z]})
                elif relation == G.PointFaceRelation.Boundary:
                    failures.append({'id':identity,'kind':'ambiguous_boundary_probe','point':[x,y,z]})
    report={'passed':not failures,'air_columns':len(columns),'volume_probes':volume_probes,
            'horizontal_face_probes':face_probes,'failures':failures}
    if failures and raise_on_failure:
        raise ValueError('Air-column validation failed: '+str(failures[0]))
    return report


def audit_solid(brep, tolerance, expected_volume=None, require_planar=True,
                require_merged=False, relative_volume_tolerance=1e-6,
                expected_surface_area=None):
    _tolerance(tolerance)
    if not brep.IsValid or not brep.IsSolid:
        raise ValueError('Invalid or open Brep')
    naked = len(brep.DuplicateNakedEdgeCurves(True, True) or [])
    if naked:
        raise ValueError('Naked edges remain')
    planar = sum(f.IsPlanar(tolerance) for f in brep.Faces)
    if require_planar and planar != brep.Faces.Count:
        raise ValueError('A wrapped/kinked non-planar face remains')
    coplanar = 0
    for edge in brep.Edges:
        adjacent = list(edge.AdjacentFaces())
        if len(adjacent) != 2:
            raise ValueError('A boundary or non-manifold edge remains')
        ok, p = brep.Faces[adjacent[0]].TryGetPlane(tolerance)
        ok2, q = brep.Faces[adjacent[1]].TryGetPlane(tolerance)
        if ok and ok2 and G.Vector3d.CrossProduct(p.Normal, q.Normal).Length < 1e-8:
            coplanar += abs(p.DistanceTo(q.Origin)) <= tolerance
    if require_merged and coplanar:
        raise ValueError('Coplanar internal seams remain: %s' % coplanar)
    # Avoid expensive high-order moments of old NURBS walls.
    props = G.VolumeMassProperties.Compute(brep, True, False, False, False)
    if props is None or props.Volume <= tolerance ** 3:
        raise ValueError('Non-positive volume; check orientation or degeneracy')
    volume = props.Volume
    if expected_volume is not None:
        if not math.isfinite(expected_volume) or expected_volume <= 0:
            raise ValueError('Expected volume must be positive')
        if abs(volume - expected_volume) > max(tolerance ** 3, expected_volume * relative_volume_tolerance):
            raise ValueError('Volume differs from independent area-height sum')
    surface_area = _area(brep)
    if expected_surface_area is not None:
        if not math.isfinite(expected_surface_area) or expected_surface_area <= 0:
            raise ValueError('Expected surface area must be positive')
        if abs(surface_area-expected_surface_area) > max(tolerance**2,expected_surface_area*1e-6):
            raise ValueError('Surface area differs from independent shell area')
    return {'valid': True, 'solid': True, 'naked_edges': naked,
            'faces': brep.Faces.Count, 'planar_faces': planar,
            'coplanar_internal_edges': coplanar, 'volume': volume, 'surface_area': surface_area}


def _join(faces, tolerance):
    expected_area = sum(_area(face) for face in faces)
    joined = G.Brep.JoinBreps(faces, tolerance)
    if not joined:
        raise ValueError('Shell join returned no Breps')
    for b in joined:
        b.MergeCoplanarFaces(tolerance)
        if b.SolidOrientation == G.BrepSolidOrientation.Inward:
            b.Flip()
        audit_solid(b, tolerance, require_merged=True)
    actual_area = sum(_area(b) for b in joined)
    if abs(actual_area-expected_area) > max(tolerance**2,expected_area*1e-6):
        raise ValueError('Surface area changed during shell join/coplanar merge')
    return list(joined)


def build_staged_shell(component, origin=(0, 0, 0), tolerance=0.01,
                       expected_solid_count=None, air_columns=None):
    """Schema from plan_stages.py; returns (breps, audit report).

    origin is a final XYZ translation. Build in local coordinates first.
    No BooleanUnion fallback that silently accepts separate height slices.
    """
    _tolerance(tolerance)
    if len(origin) != 3 or not all(math.isfinite(v) for v in origin):
        raise ValueError('Expected finite XYZ origin')
    faces = []
    previous = None
    for lv in component['levels']:
        z0, z1 = lv['z0'], lv['z1']
        if not all(math.isfinite(v) for v in (z0, z1)) or z1 <= z0:
            raise ValueError('Invalid height stage')
        if previous is not None and abs(previous - z0) > tolerance:
            raise ValueError('Height stages are not contiguous')
        previous = z1
        for p in lv['polygons']:
            for ring in [p['outer']] + p.get('holes', []):
                curve = _ring(ring, z0, tolerance)
                for segment in curve.DuplicateSegments():
                    faces.append(G.Surface.CreateExtrusion(
                        segment, G.Vector3d(0, 0, z1 - z0)).ToBrep())
    cap_reports=[]
    for cap in component['caps']:
        if not math.isfinite(cap['z']):
            raise ValueError('Invalid cap height')
        for p in cap['polygons']:
            face,cap_report = create_planar_cap(p,cap['z'],tolerance)
            faces.append(face); cap_reports.append(cap_report)
    expected_surface_area = sum(_area(face) for face in faces)
    breps = _join(faces, tolerance)
    if expected_solid_count is not None and len(breps) != expected_solid_count:
        raise ValueError('Unexpected disconnected solids: %s' % len(breps))
    reports = [audit_solid(b, tolerance, require_merged=True) for b in breps]
    expected = component['expected_volume']
    if not math.isfinite(expected) or expected <= 0:
        raise ValueError('Invalid expected volume')
    if abs(sum(r['volume'] for r in reports) - expected) > max(tolerance ** 3, expected * 1e-6):
        raise ValueError('Shell volume differs from stage area-height sum')
    xf = G.Transform.Translation(*origin)
    for b in breps:
        if not b.Transform(xf):
            raise ValueError('Final translation failed')
    reports = [audit_solid(b, tolerance, require_merged=True) for b in breps]
    if abs(sum(r['volume'] for r in reports) - expected) > max(tolerance ** 3, expected * 1e-6):
        raise ValueError('Volume drift after translation; review coordinate magnitude')
    actual_surface_area = sum(r['surface_area'] for r in reports)
    if abs(actual_surface_area-expected_surface_area) > max(tolerance**2,expected_surface_area*1e-6):
        raise ValueError('Surface area drift after final translation')
    air_report = audit_air_columns(breps,air_columns,tolerance) if air_columns is not None else None
    return breps, {'solid_count': len(breps), 'expected_volume': expected,
                   'expected_surface_area': expected_surface_area,
                   'surface_area': actual_surface_area, 'caps':cap_reports,
                   'air_validation':air_report, 'solids': reports}


def extrude_profile(profile, vector, tolerance=0.01):
    """Closed planar straight-edged stair/section curve -> one capped solid."""
    _tolerance(tolerance)
    ok, plane = profile.TryGetPlane(tolerance)
    if not profile.IsClosed or not ok or not vector.IsValid:
        raise ValueError('Expected a closed planar profile and valid vector')
    if abs(G.Vector3d.Multiply(plane.Normal, vector)) <= tolerance:
        raise ValueError('Extrusion vector lies in profile plane')
    segments = profile.DuplicateSegments()
    if not segments or any(not s.IsLinear(tolerance) or s.GetLength() <= tolerance for s in segments):
        raise ValueError('This builder requires straight non-degenerate edges; retain arcs with another method')
    faces = [G.Surface.CreateExtrusion(s, vector).ToBrep() for s in segments]
    caps = G.Brep.CreatePlanarBreps(profile, tolerance)
    if not caps or len(caps) != 1:
        raise ValueError('Profile cap must be one planar region')
    faces.append(caps[0])
    end = caps[0].DuplicateBrep()
    end.Transform(G.Transform.Translation(vector))
    faces.append(end)
    breps = _join(faces, tolerance)
    if len(breps) != 1:
        raise ValueError('Profile extrusion did not produce one solid')
    area = G.AreaMassProperties.Compute(profile).Area
    expected = area * abs(G.Vector3d.Multiply(plane.Normal, vector))
    report = audit_solid(breps[0], tolerance, expected, require_merged=True)
    return breps[0], report
