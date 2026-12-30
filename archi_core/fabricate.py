"""RhinoCommon builders. Model coordinates mm, section dimensions explicit."""
import math
from .coordination import outline


def closed(g):
    import Rhino.Geometry as G
    if not g or not g.IsValid or not g.IsSolid:
        raise ValueError("expected a valid closed Brep")
    if g.SolidOrientation==G.BrepSolidOrientation.Inward:
        g.Flip()
    return g


def prism(points,direction,tol=.001):
    import Rhino.Geometry as G
    curve=G.PolylineCurve([G.Point3d(*p) for p in points])
    if not curve.IsClosed:raise ValueError("open profile")
    body=G.Surface.CreateExtrusion(curve,G.Vector3d(*direction)).ToBrep()
    return closed(body.CapPlanarHoles(tol))


def flight(leg,depth=300):
    x,y=leg['start']
    dx,dy=[(b-a)/leg['length'] for a,b in zip(leg['start'],leg['end'])]
    width=leg['width']
    section=outline(leg['length'],leg['count'],leg['rise'],depth)
    pts=[(x+u*dx+dy*width/2,y+u*dy-dx*width/2,leg['z']+z) for u,z in section]
    return prism(pts,(-dy*width,dx*width,0))


def pad(row,depth=300):
    pts=row['xy']
    return prism([(x,y,row['z']-depth) for x,y in pts+[pts[0]]],(0,0,depth))


def deck(plan,base,depth,tol=.001):
    import Rhino.Geometry as G
    def ring(pts):
        return G.PolylineCurve([G.Point3d(x,y,base) for x,y in pts])
    curves=[ring(p) for p in [plan['deck']['outer']]+plan['deck']['holes']]
    faces=G.Brep.CreatePlanarBreps(curves,tol)
    if not faces or len(faces)!=1:raise ValueError("deck regions")
    line=G.LineCurve(G.Point3d(0,0,base),G.Point3d(0,0,base+depth))
    g=closed(faces[0].Faces[0].CreateExtrusion(line,True))
    for x,y,r in plan.get('circles',[]):
        tool=G.Cylinder(G.Circle(G.Plane(G.Point3d(x,y,base-5),G.Vector3d.ZAxis),r),depth+10).ToBrep(True,True)
        bits=G.Brep.CreateBooleanDifference(g,tool,tol)
        if not bits or len(bits)!=1:raise ValueError(('column cut',x,y))
        g=closed(bits[0])
    return g


def rounded_rail(path,width=80,height=40,radius=20,tol=.001):
    """Transport a round-top section between mitre planes by oblique projection."""
    import Rhino.Geometry as G
    if radius<=0 or 2*radius>=width or radius>=height:raise ValueError("invalid radius")
    pts=[G.Point3d(*p) for p in path]
    ts=[]
    for p,q in zip(pts,pts[1:]):
        t=q-p
        if not t.Unitize():raise ValueError("short segment")
        ts.append(t)
    side=G.Vector3d.CrossProduct(ts[0],G.Vector3d.ZAxis)
    if not side.Unitize():raise ValueError("need nonvertical start")
    up=G.Vector3d.CrossProduct(side,ts[0])
    def point(x,z):return pts[0]+side*x+up*z
    x=width/2;z=height/2;r=radius;h=r/math.sqrt(2)
    A,B,C,D,E,F=[point(*p) for p in [(-x,-z),(x,-z),(x,z-r),(x-r,z),(r-x,z),(-x,z-r)]]
    curves=[G.LineCurve(A,B),G.LineCurve(B,C),G.ArcCurve(G.Arc(C,point(x-r+h,z-r+h),D)),
            G.LineCurve(D,E),G.ArcCurve(G.Arc(E,point(r-x-h,z-r+h),F)),G.LineCurve(F,A)]
    ring=[c.ToNurbsCurve() for c in curves]
    def cap(cs):
        return G.Brep.CreatePlanarBreps(G.Curve.JoinCurves(cs,tol),tol)[0]
    faces=[cap(ring)]
    for i,t in enumerate(ts):
        n=t+ts[i+1] if i+1<len(ts) else t
        if n*t<.001:raise ValueError('reversed path')
        ends=[]
        for c in ring:
            e=c.DuplicateCurve()
            for j in range(c.Points.Count):
                cp=c.Points[j];p=cp.Location
                advance=((pts[i+1]-p)*n)/(t*n)
                if advance<=tol:raise ValueError('mitre overlaps')
                e.Points.SetPoint(j,p+t*advance,cp.Weight)
            faces.append(G.NurbsSurface.CreateRuledSurface(c,e).ToBrep())
            ends.append(e)
        ring=ends
    faces.append(cap(ring))
    joined=G.Brep.JoinBreps(faces,tol)
    if not joined or len(joined)!=1:raise ValueError("rail join failed")
    return closed(joined[0])


def unified(parts,tol=.0001):
    import Rhino.Geometry as G
    g=parts[0]
    for part in parts[1:]:
        pieces=G.Brep.CreateBooleanUnion([g,part],tol)
        if not pieces or len(pieces)!=1:raise ValueError("unjoined flight")
        g=closed(pieces[0])
    return g
