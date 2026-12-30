"""Rhino Python 3. Stage an allowlisted edit without touching the active document."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os


def snapshot(f):
    result = {}
    for o in f.Objects:
        a, g = o.Attributes, o.Geometry
        key = str(a.ObjectId)
        if key in result or not g:
            raise ValueError(key)
        result[key] = (g.GetType().Name, g.DataCRC(0), a.LayerIndex, a.Name,
                       a.MaterialIndex, str(a.ColorSource), a.ObjectColor.ToArgb(),
                       tuple(sorted((k, a.GetUserString(k)) for k in a.GetUserStrings().AllKeys)),
                       tuple(a.GetGroupList() or []))
    return result


def structure(f):
    return ([(str(l.Id), l.FullPath) for l in f.AllLayers],
            sorted((str(b.Id), b.Name, sorted(map(str, b.GetObjectIds())))
                   for b in f.AllInstanceDefinitions))


def patch(source, destination, allowed, edit):
    """edit receives detached copies {guid: (geometry, attributes)}. Replace only."""
    import Rhino as R
    from System import Guid
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    keys = set(allowed)
    if not keys:
        raise ValueError("empty scope")
    f = R.FileIO.File3dm.Read(str(source))
    if not f:
        raise ValueError("unreadable file")
    try:
        if f.Settings.ModelUnitSystem != R.UnitSystem.Millimeters:
            raise ValueError("expected millimeters")
        old = snapshot(f)
        tables = structure(f)
        if not keys <= old.keys():
            raise ValueError("unknown GUID")
        work = {}
        for k in keys:
            o = f.Objects.FindId(Guid(k))
            if o.Attributes.IsInstanceDefinitionObject:
                raise ValueError("shared definition")
            work[k] = (o.Geometry.Duplicate(), o.Attributes.Duplicate())
        edit(work)
        if work.keys() != keys:
            raise ValueError("scope changed")
        for k, (g, a) in work.items():
            if (not g.IsValid or str(a.ObjectId) != k or a.LayerIndex != old[k][2]
                    or g.GetType().Name != old[k][0]):
                raise ValueError("invalid replacement " + k)
            if not f.Objects.Delete(Guid(k)) or str(f.Objects.Add(g, a)) != k:
                raise ValueError("GUID not retained " + k)
        planned = snapshot(f)
        with TemporaryDirectory(dir=str(destination.parent)) as tmp:
            path = Path(tmp) / "stage.3dm"
            if not f.Write(str(path), 8):
                raise IOError("write failed")
            check = R.FileIO.File3dm.Read(str(path))
            try:
                new = snapshot(check)
                if (new.keys() != old.keys() or structure(check) != tables or
                        check.Settings.ModelUnitSystem != f.Settings.ModelUnitSystem):
                    raise ValueError("identity or tables changed")
                drift = [k for k in old if new[k] != (planned if k in keys else old)[k]]
                if drift:
                    raise ValueError(("unexpected drift", len(drift), drift[:3]))
                changed = sorted(k for k in old if old[k] != new[k])
                os.link(str(path), str(destination))
                return dict(objects=len(old), changed=changed, unchanged=len(old)-len(changed),
                            layers=len(tables[0]), definitions=len(tables[1]))
            finally:
                check.Dispose()
    finally:
        f.Dispose()
