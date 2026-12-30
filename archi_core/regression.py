"""Whole-file comparison for Rhino Python 3. No dependency on project paths."""
from collections import Counter
from time import perf_counter


def inspect_model(path):
    import Rhino as R
    start = perf_counter()
    f = R.FileIO.File3dm.Read(str(path))
    if not f:
        raise ValueError("cannot read model")
    try:
        if f.Settings.ModelUnitSystem != R.UnitSystem.Millimeters:
            raise ValueError("expected millimetres")
        layers = {l.Index:l.FullPath for l in f.AllLayers}
        defs = {d.Id:d.Name for d in f.AllInstanceDefinitions}
        objects = {}
        for o in f.Objects:
            a, g = o.Attributes, o.Geometry
            key = str(a.ObjectId)
            if key in objects:
                raise ValueError("duplicate GUID")
            category = (layers[a.LayerIndex],a.GetUserString("AIFloor") or "",
                        a.GetUserString("AIRole") or "",g.GetType().Name)
            if isinstance(g,R.Geometry.InstanceReferenceGeometry):
                signature = (defs[g.ParentIdefId],tuple(round(g.Xform[i,j],9)
                             for i in range(4) for j in range(4)))
            else:
                signature = g.DataCRC(0)
            objects[key] = (category, signature)
        return objects,dict(objects=len(objects), layers=len(layers),definitions=len(defs),
                            seconds=perf_counter()-start,version=f.ArchiveVersion)
    finally:
        f.Dispose()


def compare(reference, candidate):
    a,b = Counter(reference.values()),Counter(candidate.values())
    def rows(c):
        tally = Counter()
        for (category,_),n in c.items():
            tally[category]+=n
        return [dict(category=list(k),count=n) for k,n in sorted(tally.items())]
    common = reference.keys() & candidate.keys()
    return dict(matched=sum((a&b).values()), reference_only=rows(a-b),
                candidate_only=rows(b-a),common_ids=len(common),
                same_id_changed=sorted(k for k in common if reference[k]!=candidate[k]))


def benchmark(paths,reference,candidate):
    inventory,stats = {},{}
    for key,path in paths.items():
        inventory[key],stats[key] = inspect_model(path)
    return dict(stats=stats,comparison=compare(inventory[reference],inventory[candidate]),
                baseline={key:compare(value,inventory[candidate]) for key,value in inventory.items()
                          if key not in (reference,candidate)})


def verify_delta(old, candidate, removed, added, allowed_layers):
    """Gate additions/deletions against the writer's ledger. Same IDs must survive unchanged."""
    gone, born = set(removed), set(added)
    if gone != old.keys()-candidate.keys() or born != candidate.keys()-old.keys():
        raise ValueError("unplanned identity change")
    if any(old[k]!=candidate[k] for k in old.keys() & candidate.keys()):
        raise ValueError("retained geometry changed")
    for data, keys in ((old,gone),(candidate,born)):
        if any(data[k][0][0] not in allowed_layers for k in keys):
            raise ValueError("layer outside scope")
    return dict(retained=len(old)-len(gone),added=len(born),removed=len(gone))
