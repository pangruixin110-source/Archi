"""Offline changeset compiler. Input is a JSON manifest, paths relative to it."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from .dependencies import retarget_plan
from .revision import plan_update, read_dxf, vector_delta


def compile_revision(manifest):
    manifest=Path(manifest)
    cfg=json.loads(manifest.read_text(encoding="utf8"))
    def read(name):
        return json.loads((manifest.parent/name).read_text(encoding="utf8"))
    result={}
    if "cad" in cfg:
        versions=[]
        result["review"]={}
        for key in ("old","new"):
            pair=cfg["cad"][key]
            frames={f["role"]+"-"+f["floor"]:[*f["origin"],*f["max"]]
                    for f in read(pair["frames"])}
            if not frames or len(frames)!=len(read(pair["frames"])):
                raise ValueError("missing or duplicate frames")
            rows,rejected=read_dxf(manifest.parent/pair["file"],frames,cfg["layers"],cfg["chord_mm"])
            versions.append(rows)
            result["review"][key]=rejected
        result["vectors"]=vector_delta(*versions,cfg["layers"],cfg["grid_mm"])
    if "plans" in cfg:
        old,new=[read(cfg["plans"][key]) for key in ("old","new")]
        options=cfg.get("tolerances",{})
        result["actions"]=plan_update(old,new,**options)
        if "stress" in cfg:
            stress=retarget_plan(new,**cfg["stress"])
            result["impact"]=plan_update(new,stress,**options)
            result["adjusted"]=stress
    if not result:
        raise ValueError("expected cad or plans")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("out")
    args=parser.parse_args()
    start=perf_counter()
    report=compile_revision(args.manifest)
    with open(args.out,"x",encoding="utf8") as out:
        json.dump(report,out,ensure_ascii=False,allow_nan=False)
    print("seconds",perf_counter()-start)
