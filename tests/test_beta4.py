import unittest
from graphlib import CycleError
from archi_core.linkage import (Graph, affine, compile_graph, check_motion,
    match_bays, stack_from_slabs, stair_constraints, section_contacts)


class LinkageTests(unittest.TestCase):
    def test_closure(self):
        g=Graph()
        g.add('floor','z')
        g.add('wall','shape','floor')
        g.add('window','block','wall')
        g.add('other','protected')
        self.assertEqual(g.affected(['floor']),{'floor','wall','window'})

    def test_cycle_and_missing(self):
        g=Graph()
        g.add('a','z','b')
        with self.assertRaises(ValueError):g.order()
        g.add('b','z','a')
        with self.assertRaises(CycleError):g.order()

    def test_duplicate(self):
        g=Graph()
        g.add('x','z')
        with self.assertRaises(ValueError):g.add('x','z')

    def test_anchor(self):
        scale,offset=affine(800,2000,0,100)
        self.assertAlmostEqual(800*scale+offset,800)
        self.assertAlmostEqual(2000*scale+offset,2100)
        with self.assertRaises(ValueError):affine(10,20,0,-10)

    def test_motion(self):
        before={'w':[[0,0,800],[2,2,2000]]}
        after={'w':[[0,0,800],[2,2,2100]]}
        graph=compile_graph({'w':dict(definition=False,b=before['w'])},
             {'T':{'A':0,'B':3000}},'A','B',100,
             {'w':dict(mode='span',stack='T',floor='A',anchors=[800,2000])})
        self.assertFalse(check_motion(graph,before,after))
        self.assertIn('w',check_motion(graph,before,before))

    def test_split_datum(self):
        records={n:dict(l='slab',u={'AIFloor':'A'},definition=False,b=[[0,0,0],[1,1,n]]) for n in [1,2]}
        with self.assertRaises(ValueError):stack_from_slabs(records,'slab',['A'])

    def test_steps(self):
        rec=dict(u={'StairCore':'a','StairRiserCount':'2'},steps=[100,200])
        self.assertEqual(stair_constraints({'i':rec},0,200)['a']['rise'],100)
        rec['steps']=[110,200]
        with self.assertRaises(ValueError):stair_constraints({'i':rec},0,200)

    def test_ambiguous_wall(self):
        bb=[[0,0,0],[1,1,2]]
        with self.assertRaises(ValueError):match_bays({'i':dict(b=bb)},['i'],[bb,bb])

    def test_contact(self):
        p=[[[0,0],[2,0],[2,2],[0,2],[0,0]]]
        q=[[[4,0],[5,0],[5,1],[4,1],[4,0]]]
        r=section_contacts(p,{'w':p},{'c':q})
        self.assertEqual(r['wall_area_mm2'],4)
        self.assertEqual(r['columns']['c']['gap_mm'],2)

    def test_definition(self):
        with self.assertRaises(ValueError):
            compile_graph({'x':dict(definition=True)},{'S':{'A':0,'B':1}},'A','B',1,{'x':{}})
