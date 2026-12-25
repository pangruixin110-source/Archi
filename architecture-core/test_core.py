import unittest
from shapely.geometry import box
from architecture import Architecture as A
class Test(unittest.TestCase):
 def setUp(self):
  self.tree={'brief':{'room':dict(min=70,unit='m²',basis='projection')}}
  self.spec={k:dict(sources=[['brief','room']],base=[10,9]) for k in 'AB'}
  self.spec['A'].update(editable=True,alternatives=[[9,9]])
 def test_backtrack(self):
  result,rest,log,stats=A.arrange(self.tree,box(0,0,19,9),self.spec)
  self.assertEqual(log['A']['after'],[9,9])
  self.assertGreater(stats['回溯'],0)
 def test_lock(self):
  self.spec['A']['editable']=False
  with self.assertRaises(ValueError):A.arrange(self.tree,box(0,0,19,9),self.spec)
 def test_basis(self):
  self.tree['brief']['room']['basis']='net'
  with self.assertRaises(ValueError):A.arrange(self.tree,box(0,0,19,9),self.spec)
 def test_scope(self):
  with self.assertRaises(ValueError):A.protect({'x':{'before':{'floor':1},'after':{'floor':2}}},lambda r:r['floor']==2)
