import tempfile
import unittest
from pathlib import Path

import rhino3dm as r
from shapely.geometry import box

from archi_core.io3dm import ModelBuilder, MixedModel
from archi_core.model import Prism


class Beta2(unittest.TestCase):
    def test_stable_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            def build(n, namespace, height):
                path = Path(folder) / (n + ".3dm")
                builder = ModelBuilder(namespace)
                parts = [Prism(k, box(i, 0, i+1, 2), 0, height if i else 5)
                         for i, k in enumerate(("A", "B"))]
                builder.write(parts if n == "a" else parts[::-1], path)
                return {v.Attributes.Name: k for k, v in
                        builder.read(path, mode="mixed").by_id.items()}
            first = build("a", "campus", 10)
            self.assertEqual(first, build("b", "campus", 20))
            self.assertFalse(set(first.values()) & set(build("c", "other", 10).values()))

    def test_mixed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mixed.3dm"
            doc = r.File3dm()
            doc.Settings.ModelUnitSystem = r.UnitSystem.Millimeters
            doc.Objects.AddPoint(r.Point3d(1, 2, 3))
            doc.Objects.AddBrep(r.Brep.CreateFromSphere(r.Sphere(r.Point3d(0,0,0), 5)))
            self.assertTrue(doc.Write(str(path), 8))
            data = ModelBuilder.read(path)
            self.assertIsInstance(data, MixedModel)
            self.assertEqual(len(data.by_id), 2)
            with self.assertRaises(ValueError):
                ModelBuilder.read(path, mode="prisms")
