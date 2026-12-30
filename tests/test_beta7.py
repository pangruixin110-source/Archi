import unittest
from archi_core.bay import *
class TestBay(unittest.TestCase):
    def test_search(self):
        rows=compare(4000,3900,2700)
        self.assertEqual(len(rows),4)
        self.assertEqual(sum(rows[0]['counts']),27)
    def test_asymmetric(self):
        self.assertEqual(staggered(4000,4230,3650,3030,gap=20)['counts'],[8,8,11])
        self.assertIsNone(staggered(4000,3000,2000,3000))
    def test_split(self):
        self.assertEqual(split_runs(4000,3650,2900),(15,12))
        self.assertIsNone(split_runs(4000,2500,2000))
    def test_unknown(self):
        q=check([14,13],4000/27,[260,260],[1240]*2,1240)
        self.assertTrue(q['steps'])
        self.assertIsNone(q['capacity'])
        self.assertIsNone(q['fire_separation'])
    def test_size(self):
        q=check([14,13],4000/27,[259,260],[1199]*2,1100)
        self.assertFalse(any(q[k]for k in ('steps','landing','baseline_width')))
    def test_beam(self):
        self.assertEqual(beam(4000,['A','B'],10)['moment_kNm'],20)
        self.assertIsNone(beam(4000,[None,'B'],10)['moment_kNm'])
        self.assertIsNone(beam(4000,['A','A'],10)['reaction_kN'])
    def test_wall(self):
        from shapely import box
        wall=box(0,0,10,1)
        with self.assertRaises(ValueError):portal(wall,wall,wall)
        self.assertEqual(portal(wall,box(1,0,3,1),box(7,0,9,1))[1].area,2)
