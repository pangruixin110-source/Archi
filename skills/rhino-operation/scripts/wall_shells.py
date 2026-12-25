"""Build validated closed RhinoCommon wall Breps from a staged XY polygon plan.

Run inside Rhino. This module creates geometry in memory only; the caller owns
source recognition, clipping, document writes, layer assignment and manifests.
Component schema: levels[{z0,z1,polygons[{outer,holes}]}],
caps[{z,polygons}], expected_volume. Coordinates are local millimeters.
"""
import Rhino


def build_wall_shell(component, origin=(0, 0), tolerance=0.01):
    G = Rhino.Geometry
    faces = []

    def curve(coords, z):
        return G.PolylineCurve([G.Point3d(p[0], p[1], z) for p in coords])

    for level in component['levels']:
        for polygon in level['polygons']:
            for ring in [polygon['outer']] + polygon.get('holes', []):
                surface = G.Surface.CreateExtrusion(
                    curve(ring, level['z0']),
                    G.Vector3d(0, 0, level['z1'] - level['z0']))
                if surface is None:
                    raise ValueError('Wall side extrusion failed')
                faces.append(surface.ToBrep())
    for cap in component['caps']:
        for polygon in cap['polygons']:
            curves = [curve(polygon['outer'], cap['z'])]
            curves.extend(curve(h, cap['z']) for h in polygon.get('holes', []))
            planar = G.Brep.CreatePlanarBreps(curves, tolerance)
            if not planar:
                raise ValueError('Wall horizontal cap failed')
            faces.extend(planar)
    joined = G.Brep.JoinBreps(faces, tolerance * 2)
    if not joined:
        raise ValueError('Wall shell join failed')
    for brep in joined:
        if not brep.IsValid or not brep.IsSolid:
            raise ValueError('Wall shell is invalid or open')
        if len(brep.DuplicateNakedEdgeCurves(True, True) or []):
            raise ValueError('Wall shell has naked edges')
    volume = sum(abs(G.VolumeMassProperties.Compute(b).Volume) for b in joined)
    expected = component['expected_volume']
    if abs(volume - expected) > max(1.0, abs(expected) * 1e-6):
        raise ValueError('Wall shell volume differs from staged area-height sum')
    for brep in joined:
        if brep.SolidOrientation == G.BrepSolidOrientation.Inward:
            brep.Flip()
        brep.MergeCoplanarFaces(tolerance)
        brep.Transform(G.Transform.Translation(origin[0], origin[1], 0))
        if not brep.IsValid or not brep.IsSolid:
            raise ValueError('Wall shell failed final geometry validation')
    return list(joined)


def build_wall_shell_with_staged_fallback(component, origin=(0, 0), tolerance=0.01):
    """Keep the original shell route; repair topological joins with closed stages.

    Boolean union is accepted only if valid, closed and volume-preserving.
    Otherwise the non-overlapping closed height stages are returned separately.
    No document writes occur. Callers should record when multiple parts remain.
    """
    try:
        return build_wall_shell(component, origin, tolerance)
    except ValueError:
        pass
    G = Rhino.Geometry
    pieces = []
    for level in component['levels']:
        for polygon in level['polygons']:
            def curve(ring):
                return G.PolylineCurve([
                    G.Point3d(p[0], p[1], level['z0']) for p in ring])
            curves = [curve(polygon['outer'])]
            curves.extend(curve(h) for h in polygon.get('holes', []))
            planar = G.Brep.CreatePlanarBreps(curves, tolerance)
            if not planar:
                raise ValueError('Staged wall planar cap failed')
            path = G.LineCurve(G.Point3d(0, 0, 0),
                               G.Point3d(0, 0, level['z1'] - level['z0']))
            for face in planar:
                brep = face.Faces[0].CreateExtrusion(path, True)
                if brep is None or not brep.IsValid or not brep.IsSolid:
                    raise ValueError('Staged wall extrusion invalid')
                pieces.append(brep)
    merged = G.Brep.CreateBooleanUnion(pieces, tolerance)
    result = (list(merged) if merged and
              all(b.IsValid and b.IsSolid for b in merged) else pieces)
    volume = sum(abs(G.VolumeMassProperties.Compute(b).Volume) for b in result)
    expected = component['expected_volume']
    if abs(volume - expected) > max(1.0, abs(expected) * 1e-6):
        raise ValueError('Staged wall volume mismatch')
    for brep in result:
        if len(brep.DuplicateNakedEdgeCurves(True, True) or []):
            raise ValueError('Staged wall has naked edges')
        if brep.SolidOrientation == G.BrepSolidOrientation.Inward:
            brep.Flip()
        brep.Transform(G.Transform.Translation(origin[0], origin[1], 0))
    return result
