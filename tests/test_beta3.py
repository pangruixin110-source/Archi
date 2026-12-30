import unittest
from copy import deepcopy
from shapely.geometry import box
from archi_core.model import Storey, Wall, Door, Window, Stair, Column, Slab, Railing
from archi_core.dependencies import propagate, member_schedule, restack, retarget_plan
from archi_core.revision import dispatch, plan_update, vector_delta
from archi_core.regression import compare


def plan():
    return {"A":dict(z=0,height=3000,wall_top=2800,window_head=2400,window_sill=900,
        doors=[],window_axes=[],components=[dict(index=3,origin=[0,0,0],component=dict(
        levels=[dict(z0=0,z1=2800,polygons=[dict(outer=[[0,0],[3,0],[3,3],[0,3]])])],
        caps=[dict(z=2800)]))])}


class Beta3(unittest.TestCase):
    def setUp(self):
        a,b=self.stack=[Storey("A",0,3000),Storey("B",3000,6000)]
        stair=Stair("t",0,(150,)*20,300,1000)
        self.items={"A":[Wall("w",a,5000,200,[Window("x",0,1000,900,600),
             Door("d",1500,900,2100)]),Column.between("c",box(0,0,1,1),a,b),
             stair,Railing(stair,900)],"B":[Slab.at("s",box(0,0,2,2),3000,100)]}

    def test_stack(self):
        levels,items=propagate(self.stack,"A",3200,self.items,{("A","c"):"B"})
        wall,col,stair,rail=items["A"]
        self.assertEqual(wall.openings[0].limits(wall.storey),(900,2600))
        self.assertEqual(wall.openings[1].limits(wall.storey),(0,2100))
        self.assertEqual((col.top,stair.parts()[-1].top,rail.rail_path()[-1][2],
                          items["B"][0].top),(6200,3200,4100,3200))
        self.assertEqual(self.stack[1].base,3000)

    def test_guards(self):
        with self.assertRaises(ValueError):propagate(self.stack,"A",3200,self.items,max_rise=155)
        with self.assertRaises(ValueError):restack(self.stack[::-1],"B",3000)
        with self.assertRaises(ValueError):retarget_plan(plan(),"A",2650,2100)
        with self.assertRaises(ValueError):plan_update(plan(),{})

    def test_bands(self):
        a=plan(); b=retarget_plan(a,"A",3100,2100)
        c=b["A"]["components"][0]["component"]
        self.assertEqual((c["caps"][0]["z"],c["expected_volume"]),(2900,26100))
        self.assertEqual(plan_update(a,b)["A"]["new_build"],[3])

    def test_dispatch(self):
        a=plan(); b=deepcopy(a)
        self.assertIsNone(dispatch(a,b,None))
        b["A"]["components"][0]["origin"][0]+=2
        class Adapter:
            def build_wall(self,f,c,p):return c["index"]
            def commit(self,delta,built,p):return built
        self.assertEqual(dispatch(a,b,Adapter()),{("A",3):3})

    def test_vector(self):
        a=dict(layer="a",xy=[[0,0],[1,0]])
        b=dict(layer="a",xy=a["xy"][::-1])
        d=vector_delta({"F":[a,a]},{"F":[b]},["a"],.01)
        self.assertEqual(d["F"]["removed"],{"a":1})

    def test_legacy(self):
        row=dict(AIFloor="A",AIRole="stair_solid",StairRiserCount="20",
                 StairRiser="150",StairUpperFloor="B")
        self.assertEqual(member_schedule(self.stack,"A",3200,{"t":row})["actions"]["t"]["rise"],160)
        self.assertIn("t",member_schedule(self.stack,"A",3200,{"t":row},155)["review"])

    def test_multiplicity(self):
        v=(("layer","A","wall","Brep"),1)
        self.assertEqual(compare({"a":v,"b":v},{"c":v})["matched"],1)

    def test_ledger(self):
        from archi_core.regression import verify_delta
        v=(("walls","A","wall","Brep"),1)
        a={"a":v};b={"b":v}
        with self.assertRaises(ValueError):verify_delta(a,b,[],[],["walls"])
        with self.assertRaises(ValueError):verify_delta(a,b,["a"],["b"],["doors"])
        self.assertEqual(verify_delta(a,b,["a"],["b"],["walls"])["added"],1)
