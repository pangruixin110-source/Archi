"""Apply a resolved linkage graph to a copy in Rhino Python. No active document edits."""
import json
import math
from .patch3dm import patch


def apply_graph(source, destination, graph, replacements, update):
    import Rhino as R
    G = R.Geometry
    jobs = graph["jobs"]
    if set(replacements) != {k for k,v in jobs.items() if v["mode"]=="rebuild"}:
        raise ValueError("incomplete rebuild set")

    def edit(work):
        for k, job in jobs.items():
            g, a = work[k]
            solid = isinstance(g,(G.Brep,G.Extrusion)) and g.IsSolid
            scale, offset = job["scale"],job["offset"]
            if not (math.isfinite(scale) and scale>0 and math.isfinite(offset)):
                raise ValueError("invalid transform")
            if job["mode"]=="rebuild":
                g=replacements[k]
            elif scale!=1 or offset:
                t=G.Transform.Identity
                t.M22=scale
                t.M23=offset
                if isinstance(g,G.InstanceReferenceGeometry):
                    g=G.InstanceReferenceGeometry(g.ParentIdefId,t*g.Xform)
                elif not g.Transform(t):
                    raise ValueError("transform failed "+k)
            if not g.IsValid or (solid and not g.IsSolid):
                raise ValueError("geometry failed "+k)
            update(a,job,graph["delta"])
            work[k]=g,a
    return patch(source,destination,jobs,edit)


def update_levels(a, job, delta):
    """Update common project tags without modifying prototype dimensions."""
    def number(field,amount):
        v=a.GetUserString(field)
        if v:
            a.SetUserString(field,format(float(v)+amount,'.14g'))
    reason=job['reason']
    if reason in ('upper','rail-geometry'):
        for field in ('WindowBottom','WindowTop','FloorBase','WallTop','FloorTop',
                      'BalconyTop','SupportElevation','TopZ'):
            number(field,delta)
        for field in ('BlockStart','BlockEnd'):
            p=a.GetUserString(field)
            if p:
                xyz=json.loads(p)
                xyz[2]+=delta
                a.SetUserString(field,json.dumps(xyz))
    elif reason in ('column','window','door','wall','fixed-base','flight','rail',
                    'lintel','jamb','fixed-wall-band'):
        number('FloorHeight',delta)
        for field in ('WindowTop','WallTop'):
            number(field,delta)
        if reason=='window':
            number('Height',delta)
        if job.get('rise') is not None:
            a.SetUserString('StairRiser',format(job['rise'],'.14g'))
    elif reason=='grand':
        number('TerminalElevation',delta)
