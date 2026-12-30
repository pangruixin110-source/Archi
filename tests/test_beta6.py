import unittest
from archi_core.retrofit import layout,screen,guard_height,refine,folded_bay,edge_zones

class Retrofit(unittest.TestCase):
    def test_shift(self):
        s=layout(4000,[3240,3241],1860,1500,True)
        self.assertEqual(s['shift'],145)
        self.assertEqual(s['counts'],[14,14])
    def test_narrow(self):
        self.assertIsNone(layout(4000,[2201]*2,969,1200,False))
    def test_bay(self):
        self.assertFalse(any(t['fits']for t in folded_bay(4000,3170,2700)))
        self.assertTrue(any(t['fits']for t in folded_bay(4000,6000,3000)))
    def test_guard(self):
        self.assertEqual(guard_height([9961],8800),1150)
        with self.assertRaises(ValueError):guard_height([9700],8800)
    def test_class(self):
        rows=[dict(core='a',id=k,hit=[2040]) for k in 'xy']
        s=screen(rows,{'x'})['a']
        self.assertEqual((s['low'],s['reserve_fail']),(1,2))
    def test_stop(self):
        self.assertEqual(refine({'x':{'contact_mm2':0}},{}),{})
        with self.assertRaises(ValueError):refine({'x':{'contact_mm2':1}},{'x':.1})
    def test_exits(self):
        from shapely import box
        hole=box(2,2,8,8)
        exit=box(2,0,4,2)
        g=edge_zones(box(0,0,10,10).difference(hole),[hole],[exit],1)
        self.assertAlmostEqual(g.area,26)
