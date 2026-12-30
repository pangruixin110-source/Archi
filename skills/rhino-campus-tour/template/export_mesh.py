"""Run through Rhino 9 MCP with SOURCE and OUTPUT set by the caller."""

import Rhino
from Rhino.Geometry import (
    BoundingBox,
    Brep,
    Extrusion,
    Mesh,
    MeshingParameters,
    Point3d,
    Transform,
)
from array import array
from collections import Counter
import json
import struct


class TourExport:
    def __init__(self, source, config):
        self.source = source
        self.config = dict(config)

    def write(self, OUTPUT):
        SOURCE, CONFIG = self.source, self.config
        model = Rhino.FileIO.File3dm.Read(SOURCE)
        if not model or model.Settings.ModelUnitSystem != Rhino.UnitSystem.Millimeters:
            raise ValueError("expected mm model")
        layers = {layer.Index: layer for layer in model.Layers}
        layer_by_id = {layer.Id: layer for layer in model.Layers}
        definitions = {
            definition.Id: definition.GetObjectIds()
            for definition in model.InstanceDefinitions
        }
        # CONFIG is a caller-supplied dictionary. Input coordinates in mm.
        origin_x, origin_y = CONFIG["origin"]
        palette = CONFIG.get("colors", {})
        floor_layers = set(CONFIG["floors"])
        wall_layers = set(CONFIG["walls"])
        surface_offsets = CONFIG.get("offsets", {})
        skip = set(CONFIG.get("skip", []))
        params = MeshingParameters.FastRenderMesh
        params.MaximumAngle = 0.35
        params.MaximumEdgeLength = 0
        params.MinimumEdgeLength = 8
        params.Tolerance = 9
        params.SimplePlanes = True
        params.RefineGrid = True

        def is_visible(layer):
            while layer:
                if not layer.IsVisible:
                    return False
                layer = layer_by_id.get(layer.ParentLayerId)
            return True

        def extract(geometry):
            if isinstance(geometry, Mesh):
                meshes = [geometry.DuplicateMesh()]
            else:
                if isinstance(geometry, Extrusion):
                    geometry = geometry.ToBrep()
                if not isinstance(geometry, Brep):
                    return None
                meshes = Mesh.CreateFromBrep(geometry, params) or []
            vertices, indices = [], []
            for mesh in meshes:
                base = len(vertices)
                vertices.extend((v.X, v.Y, v.Z) for v in mesh.Vertices)
                for face in mesh.Faces:
                    indices.extend((base + face.A, base + face.B, base + face.C))
                    if face.IsQuad:
                        indices.extend((base + face.A, base + face.C, base + face.D))
            return (vertices, indices) if indices else None

        cache = {}
        missing = Counter()
        counts = Counter()
        groups = {}

        def world(x, y, z):
            return ((x - origin_x) * 0.001, z * 0.001, (origin_y - y) * 0.001)

        def emit(obj, xf, layer_id, nested=False):
            g = obj.Geometry
            if isinstance(g, Rhino.Geometry.InstanceReferenceGeometry):
                for object_id in definitions.get(g.ParentIdefId, []):
                    child = model.Objects.FindId(object_id)
                    if child:
                        emit(child, xf * g.Xform, layer_id, True)
                return
            if nested:
                if obj.Id not in cache:
                    cache[obj.Id] = extract(g)
                result = cache[obj.Id]
            else:
                result = extract(g)
            if not result:
                if isinstance(g, (Brep, Extrusion, Mesh)):
                    missing[layer_id] += 1
                return
            raw, faces = result
            if nested:
                points = [xf * Point3d(x, y, z) for x, y, z in raw]
                raw = [(p.X, p.Y, p.Z) for p in points]
            upper = layer_id in CONFIG["upper"]
            key = (
                palette.get(
                    layer_id,
                    "#766d5b" if "扶手" in layers[layer_id].FullPath else "#dbd3bf",
                ),
                upper,
                layer_id in wall_layers,
                layer_id in floor_layers,
                layer_id in surface_offsets,
                layer_id in CONFIG.get("terrain", []),
            )
            vertices, indices = groups.setdefault(key, (array("f"), array("I")))
            base = len(vertices) // 3
            offset_z = surface_offsets.get(layer_id, 0)
            for x, y, z in raw:
                vertices.extend(world(x, y, z + offset_z))
            indices.extend(base + index for index in faces)
            counts[layer_id] += 1

        for obj in model.Objects:
            attrs = obj.Attributes
            layer_id = attrs.LayerIndex
            if (
                attrs.IsInstanceDefinitionObject
                or attrs.Mode == Rhino.DocObjects.ObjectMode.Hidden
            ):
                continue
            if layer_id not in skip and is_visible(layers[layer_id]):
                emit(obj, Transform.Identity, layer_id)

        metadata = dict(
            teaching=world(*CONFIG["target"]),
            pin=world(*CONFIG["pin"]),
            walk=world(*CONFIG["start"]),
            look=world(*CONFIG["look"]),
            focusSpan=CONFIG["span_m"],
            bounds=[world(*p) for p in CONFIG["bounds"]],
            groups=[
                dict(
                    color=color,
                    upper=upper,
                    wall=wall,
                    floor=floor,
                    flat=flat,
                    terrain=terrain,
                    vertices=len(vertices) // 3,
                    indices=len(indices),
                )
                for (color, upper, wall, floor, flat, terrain), (
                    vertices,
                    indices,
                ) in groups.items()
            ],
        )
        header = json.dumps(metadata, separators=(",", ":")).encode()
        with open(OUTPUT, "xb") as out:
            out.write(struct.pack("<I", len(header)))
            out.write(header)
            out.write(bytes((-len(header)) % 4))
            for vertices, indices in groups.values():
                vertices.tofile(out)
                indices.tofile(out)
        print(
            "geometry",
            sum(counts.values()),
            "groups",
            len(groups),
            "triangles",
            sum(len(indices) // 3 for _, indices in groups.values()),
            "unmeshed",
            dict(missing),
        )


if all(k in globals() for k in ("SOURCE", "CONFIG", "OUTPUT")):
    TourExport(globals()["SOURCE"], globals()["CONFIG"]).write(globals()["OUTPUT"])
