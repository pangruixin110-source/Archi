import unittest
from archi_core.junction import *
from shapely import box

class TestJoint(unittest.TestCase):
    def test_contact(self):
        s=seated(3000,12,150)
        self.assertEqual(s[-2],(500,0))
        self.assertEqual(min(z for x,z in s),0)
        self.assertEqual(s[0],s[-1])
    def test_invalid(self):
        with self.assertRaises(ValueError):seated(100,2,100)
    def test_floor(self):
        p=box(0,0,2000,2000)
        r=candidates(700,1900,[0,-400],[1000],1600,box(0,0,100,100),box(1800,0,2000,2000),p)
        self.assertEqual([v['feasible'] for v in r],[True,False])
    def test_select(self):
        a,b=select([dict(feasible=True,x=i)for i in (1,2)],lambda r:['hit'] if r['x']==1 else [])
        self.assertEqual(a['x'],2)
        self.assertEqual(len(b),2)
    def test_path(self):
        self.assertIsNone(trace([1,2,3],[(1,2,10),(2,1,1),(2,3,0)],1,{3}))
        self.assertEqual(trace([1,2],[(1,2,1)],1,{2}),[1,2])
    def test_fit(self):
        self.assertEqual(fit_band((0,4700),(0,4500),[(0,300)],3800,50,4000),(2400,4000))
        with self.assertRaises(ValueError):fit_band((0,100),(0,50),[],100,1,100)
    def test_closed(self):
        self.assertIsNone(retry([1],str,lambda x:{})[0])
    def test_feedback(self):
        model,attempts=retry([1,2],str,lambda x:dict(access=True,clearance=x=='2',seats=True,overlap=True,identity=True))
        self.assertEqual(model,'2')
        self.assertEqual(len(attempts),2)
    def test_tight(self):
        self.assertEqual(len(flight_options(82827.635,1240,range(0,-211,-2),82087.792,83255.79)),1)
        self.assertFalse(flight_options(82827.635,1240,range(0,-211,-2),82087.792,83255.79,edge_gap=10))
    def test_inset(self):
        p=[[0,0,0],[100,0,50]]
        self.assertEqual(inset_end(p,-1,20)[1],[80,0,40])
        self.assertEqual(p[1][0],100)
        with self.assertRaises(ValueError):inset_end(p,0,100)
    def test_volume(self):
        self.assertFalse(clear_volume({}))
        self.assertTrue(clear_volume({k:dict(tested=1,hits=[]) for k in ['2F','3F']}))
