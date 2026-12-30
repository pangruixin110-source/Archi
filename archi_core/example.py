"""python -m archi_core.example new_directory"""

import json
import sys
from pathlib import Path

from shapely.geometry import box

from .io3dm import ModelBuilder, ModelChecker
from .model import Building, Column, Door, Group, Project, Slab, Storey, Wall, Window


def main(dest):
    dest = Path(dest)
    dest.mkdir()
    level = Storey("L1", 0, 3800)
    wall = Wall(
        "W01",
        level,
        6000,
        200,
        [Window("A", 3000, 1800, 900, 600), Door("D", 500, 1000, 2200)],
    )
    slab = Slab.at("S01", box(0, 0, 6000, 4200), 0, 150).cut(
        box(1000, 2500, 2500, 4000)
    )
    column = Column.between("C01", box(5500, 3700, 6000, 4200), level, level)

    def save(name, wall):
        project = Project(
            "demo", [Building("B1", [Group(level.key, [wall, slab, column])])]
        )
        return ModelBuilder().write(
            project.inventory().values(), dest / (name + ".3dm")
        )

    diff = ModelChecker.compare(
        save("before", wall), save("after", wall.revise("A", sill=1100))
    )
    (dest / "comparison.json").write_text(json.dumps(diff, indent=2))
    return diff


if __name__ == "__main__":
    main(sys.argv[1])
