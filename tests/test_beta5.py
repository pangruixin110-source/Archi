import unittest
from shapely.geometry import box
from archi_core.coordination import (choose_rises,propose,cut_plan,outline,
                                     wall_stop,clearance_report)


class Beta5(unittest.TestCase):
    def test_keep(self):
        self.assertEqual(choose_rises(4000,24,[3080,3080],182,220)['counts'],[12,12])

    def test_changed(self):
        q=choose_rises(4000,16,[2200,2200],182,220)
        self.assertEqual(q['counts'],[11,11])
        self.assertAlmostEqual(q['rise']*22,4000)

    def test_switch(self):
        q=propose(4000,13,{'straight':[3240],'turns':[1959,1009,1959]},182,220)
        self.assertEqual(q['layout'],'turns')
        self.assertGreaterEqual(min(q['goings']),220)

    def test_no_fit(self):
        with self.assertRaises(ValueError):propose(4000,13,{'straight':[3240]},182,220)
        with self.assertRaises(ValueError):choose_rises(4000,13,[1000],0,220)

    def test_profile(self):
        p=outline(2201,11,180,300)
        self.assertEqual(p[0],p[-1])
        self.assertEqual(p[-3][1]-p[-2][1],300)

    def test_trim(self):
        self.assertEqual(wall_stop(8680,8650),8650)
        self.assertEqual(wall_stop(8000,8650),8000)

    def test_cut(self):
        a,b=cut_plan(box(0,0,10,10),[(box(2,2,4,4),75),(box(6,6,7,7),10)],
                  [box(8,8,9,9)],90,20)
        self.assertEqual((a.area,b.area),(4,95))

    def test_support(self):
        with self.assertRaises(ValueError):
            cut_plan(box(0,0,10,10),[(box(2,2,4,4),75)],[box(3,3,5,5)],90,20)

    def test_disconnect(self):
        with self.assertRaises(ValueError):
            cut_plan(box(0,0,10,10),[(box(2,-1,4,12),75)],[],90,20)

    def test_empty(self):
        with self.assertRaises(ValueError):clearance_report([],2000,['A'])

    def test_headroom(self):
        report=clearance_report([dict(core='a',hit=[1999,'s']),dict(core='a',hit=None)],2000,['a'])
        self.assertEqual(len(report['a']['blocked']),1)
