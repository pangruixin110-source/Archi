"""3DM adapter for planar prisms. Re-read the saved file before acceptance."""

from pathlib import Path
from uuid import UUID, uuid5

import rhino3dm as r
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from .model import Prism, require


class MixedModel:
    """Keep the owning File3dm alive. Never flatten blocks or guess Prism shapes."""

    def __init__(self, doc):
        self.document = doc
        self.by_id = {}
        for obj in doc.Objects:
            key = str(obj.Attributes.ObjectId)
            require(key not in self.by_id and UUID(key).int, "invalid object ID")
            self.by_id[key] = obj


class ModelBuilder:
    def __init__(self, namespace="default"):
        self.namespace = uuid5(UUID("37b5c8f3-ccf2-40f4-84b1-26f835fbef3a"), namespace)

    @staticmethod
    def extrude(part):
        p = orient(part.footprint, 1)

        def curve(ring):
            return r.PolylineCurve([r.Point3d(x, y, 0) for x, y in ring.coords])

        g = r.Extrusion()
        require(
            g.SetPathAndUp(
                r.Point3d(0, 0, part.bottom),
                r.Point3d(0, 0, part.top),
                r.Vector3d(0, 1, 0),
            ),
            "path",
        )
        require(g.SetOuterProfile(curve(p.exterior), True), "outer")
        for hole in p.interiors:
            require(g.AddInnerProfile(curve(hole)), "hole")
        require(g.IsValid and g.IsSolid, part.key)
        return g

    def write(self, items, path):
        path = Path(path)
        if path.exists():
            raise FileExistsError(path)
        doc = r.File3dm()
        doc.Settings.ModelUnitSystem = r.UnitSystem.Millimeters
        expected = {}
        for p in items:
            require(p.key not in expected, "duplicate key")
            expected[p.key] = p
            attr = r.ObjectAttributes()
            attr.Name = p.key
            attr.ObjectId = uuid5(self.namespace, p.key)
            doc.Objects.AddExtrusion(self.extrude(p), attr)
        require(expected and doc.Write(str(path), 8), "empty or write failed")
        actual = self.read(path, mode="prisms")
        require(actual.keys() == expected.keys(), "key mismatch")
        for key, p in expected.items():
            q = actual[key]
            require(
                (p.bottom, p.top) == (q.bottom, q.top)
                and p.footprint.equals(q.footprint)
                and len(p.footprint.interiors) == len(q.footprint.interiors),
                key,
            )
        return actual

    @staticmethod
    def read(path, mode="auto"):
        doc = r.File3dm.Read(str(path))
        require(
            doc and doc.Settings.ModelUnitSystem == r.UnitSystem.Millimeters, "units"
        )
        require(mode in ("auto", "mixed", "prisms"), "invalid mode")
        if mode == "mixed" or (mode == "auto" and any(
            not isinstance(o.Geometry, r.Extrusion) for o in doc.Objects
        )):
            return MixedModel(doc)
        parts = {}
        for obj in doc.Objects:
            g = obj.Geometry
            key = obj.Attributes.Name
            require(
                key
                and key not in parts
                and isinstance(g, r.Extrusion)
                and g.IsSolid
                and g.IsValid,
                "invalid extrusion",
            )
            rings = []
            for i in range(g.ProfileCount):
                c = g.Profile3d(i, 0)
                require(c.IsPolyline() and c.IsClosed, "expected closed polyline")
                rings.append([(p.X, p.Y) for p in c.TryGetPolyline()[1]])
            require(
                g.PathStart.X == g.PathEnd.X and g.PathStart.Y == g.PathEnd.Y,
                "nonvertical",
            )
            parts[key] = Prism(
                key, Polygon(rings[0], rings[1:]), g.PathStart.Z, g.PathEnd.Z
            )
        return parts


class ModelChecker:
    @staticmethod
    def compare(old, new):
        def delta(p, q):
            a, b = p.footprint, q.footprint
            return {
                "area_delta_mm2": b.area - a.area,
                "difference_mm2": a.symmetric_difference(b).area,
                "volume_delta_mm3": q.volume - p.volume,
                "holes_delta": len(b.interiors) - len(a.interiors),
                "top_delta_mm": q.top - p.top,
                "bottom_delta_mm": q.bottom - p.bottom,
                "boundary_hausdorff_discrete_mm": a.boundary.hausdorff_distance(
                    b.boundary
                ),
            }

        return {
            "missing": sorted(old.keys() - new.keys()),
            "extra": sorted(new.keys() - old.keys()),
            "changed": {
                k: delta(old[k], new[k])
                for k in sorted(old.keys() & new.keys())
                if old[k] != new[k]
            },
        }
