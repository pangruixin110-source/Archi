import unittest
from archi_core.assurance import *
class TestAssurance(unittest.TestCase):
 def test_margin(self):
  rows=search(80748,83448,82088,82690,20,1100)
  self.assertTrue(rows)
  self.assertTrue(all(min(r['gaps'])>=20 and r['clear']>=1100 for r in rows))
  self.assertFalse(search(80748,83448,82088,82690,150,1100))
 def test_unverified(self):
  self.assertFalse(walk([{'from':1,'to':2,'width':1500,'verified':None}],1,{2},1100))
  self.assertIsNone(gate({})['structure'])
 def test_route(self):
  g=[{'from':1,'to':2,'width':1100,'verified':True}]
  self.assertEqual(walk(g,1,{2},1100),[1,2])
  self.assertIsNone(walk(g,1,{2},1101))
 def test_door(self):
  from shapely import box
  self.assertAlmostEqual(swing((0,0),1,1,1,box(0,0,2,2)),math.pi/4,places=4)
  self.assertEqual(swing((0,0),1,-1,1,box(0,0,2,2)),0)
 def test_flow(self):
  self.assertIsNone(flow(None,1100,1))
  self.assertAlmostEqual(flow(110,1100,1),100)
  with self.assertRaises(ValueError):flow(10,0,1)
 def test_fe(self):
  a=beam_response(6,[0,0,4,0,0],5)
  self.assertAlmostEqual(a['M'],6)
  self.assertAlmostEqual(a['max_deflection'],4*6**3/(48*5))
  self.assertAlmostEqual(a['left'],2)
 def test_offcentre(self):
  a=beam_response(8,[0,8,0,0,0])
  self.assertAlmostEqual(a['right'],2)
  self.assertAlmostEqual(a['M'],12)
  self.assertLess(a['equilibrium'],1e-8)
 def test_no_invalid_load(self):
  with self.assertRaises(ValueError):beam_response(1,[0,-2,0])
