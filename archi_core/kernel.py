"""Keep the verified algorithms callable as standalone scripts as well."""

from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

SCRIPTS = {
    "window_levels": "window-openings",
    "plan_stages": "planar-solids",
    "planar_solids": "planar-solids",
    "ceiling_plan": "operation",
    "wall_shells": "operation",
    "rhino_geometry": "operation",
    "preprocess_regions": "cad-preprocess",
    "overlay": "cad-review-beta",
}


@lru_cache(None)
def load(name):
    path = (
        Path(__file__).resolve().parents[1]
        / "skills"
        / ("rhino-" + SCRIPTS[name])
        / "scripts"
        / (name + ".py")
    )
    spec = spec_from_file_location("archi_" + name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
