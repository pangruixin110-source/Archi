"""Immutable design input. XY in mm, Z absolute, volume in mm³."""

import itertools
from dataclasses import dataclass, replace
from math import isfinite

from shapely.affinity import scale, translate
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from .kernel import load


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def positive(*values):
    require(
        all(isfinite(x) and x > 0 for x in values),
        "expected positive finite dimensions",
    )


@dataclass(frozen=True)
class Storey:
    key: str
    base: float
    upper: float

    def __post_init__(self):
        positive(self.upper - self.base)


@dataclass(frozen=True)
class Prism:
    key: str
    footprint: Polygon
    bottom: float
    top: float

    def __post_init__(self):
        positive(self.top - self.bottom)
        p = self.footprint
        require(
            isinstance(p, Polygon) and p.is_valid and not p.has_z and p.area > 0,
            "invalid XY profile",
        )

    @property
    def volume(self):
        return self.footprint.area * (self.top - self.bottom)

    def cut(self, *holes):
        return replace(self, footprint=self.footprint.difference(unary_union(holes)))

    def parts(self):
        return (self,)


@dataclass(frozen=True)
class Slab(Prism):
    @classmethod
    def at(cls, key, outline, top, thickness):
        return cls(key, outline, top - thickness, top)


@dataclass(frozen=True)
class Column(Prism):
    @classmethod
    def between(cls, key, section, first, last):
        return cls(key, section, first.base, last.upper)


@dataclass(frozen=True)
class Window:
    key: str
    left: float
    width: float
    sill: float
    head_drop: float

    def limits(self, floor):
        v = load("window_levels").calculate(
            [{"base": floor.base, "upper": floor.upper}], self.sill, self.head_drop
        )[0]
        return v["bottom"], v["top"]


@dataclass(frozen=True)
class Door:
    key: str
    left: float
    width: float
    height: float

    def limits(self, floor):
        positive(self.height)
        return floor.base, floor.base + self.height


@dataclass(frozen=True)
class Wall:
    """Straight wall along local X. Openings drive material stages only."""

    key: str
    storey: Storey
    length: float
    thickness: float
    openings: tuple = ()

    def __post_init__(self):
        positive(self.length, self.thickness)
        object.__setattr__(self, "openings", tuple(self.openings))
        require(
            len({o.key for o in self.openings}) == len(self.openings),
            "duplicate opening",
        )
        cuts = []
        for o in self.openings:
            positive(o.width)
            z0, z1 = o.limits(self.storey)
            require(
                0 <= o.left < o.left + o.width <= self.length
                and self.storey.base <= z0 < z1 <= self.storey.upper,
                "opening outside wall",
            )
            rect = box(o.left, z0, o.left + o.width, z1)
            require(
                not any(rect.intersection(q).area for q in cuts), "overlapping openings"
            )
            cuts.append(rect)

    def revise(self, key, **changes):
        require(any(o.key == key for o in self.openings), "unknown opening")
        return replace(
            self,
            openings=tuple(
                replace(o, **changes) if o.key == key else o for o in self.openings
            ),
        )

    def parts(self):
        zs = sorted(
            {self.storey.base, self.storey.upper}.union(
                *(o.limits(self.storey) for o in self.openings)
            )
        )
        result = []
        for a, b in itertools.pairwise(zs):
            cuts = [
                box(o.left, 0, o.left + o.width, self.thickness)
                for o in self.openings
                if o.limits(self.storey)[0] <= a < o.limits(self.storey)[1]
            ]
            material = box(0, 0, self.length, self.thickness).difference(
                unary_union(cuts)
            )
            for p in getattr(material, "geoms", [material]):
                if not p.is_empty:
                    result.append(Prism(f"{self.key}/{len(result)}", p, a, b))
        require(result, "wall has no material")
        return tuple(result)

    def plan(self):
        stages = self.parts()
        zs = sorted({z for p in stages for z in (p.bottom, p.top)})
        return load("plan_stages").plan_stages(
            [
                {
                    "z0": a,
                    "z1": b,
                    "polygons": [
                        {"outer": list(p.footprint.exterior.coords)}
                        for p in stages
                        if p.bottom == a
                    ],
                }
                for a, b in itertools.pairwise(zs)
            ]
        )


@dataclass(frozen=True)
class Stair:
    key: str
    start_z: float
    rises: tuple
    run: float
    width: float

    def parts(self):
        require(len(self.rises) > 0, "no risers")
        positive(self.run, self.width, *self.rises)
        z = self.start_z
        steps = []
        for i, h in enumerate(self.rises):
            z += h
            steps.append(
                Prism(
                    f"{self.key}/{i}",
                    box(i * self.run, 0, (i + 1) * self.run, self.width),
                    self.start_z,
                    z,
                )
            )
        return tuple(steps)


@dataclass(frozen=True)
class Railing:
    stair: Stair
    height: float

    def rail_path(self):
        positive(self.height)
        return tuple(
            (p.footprint.bounds[0], 0, p.top + self.height) for p in self.stair.parts()
        )


@dataclass(frozen=True)
class Ceiling:
    key: str
    loops: tuple

    def plan(self, **dimensions):
        return load("ceiling_plan").plan(self.loops, **dimensions)


@dataclass(frozen=True)
class DormUnit:
    key: str
    prototype: tuple

    def place(self, instance, x, y, mirrored=False):
        def place(p):
            g = scale(p.footprint, xfact=-1 if mirrored else 1, origin=(0, 0))
            return replace(
                p, key=f"{self.key}/{instance}/{p.key}", footprint=translate(g, x, y)
            )

        return tuple(place(p) for p in self.prototype)


@dataclass(frozen=True)
class Group:
    key: str
    children: tuple

    def __post_init__(self):
        object.__setattr__(self, "children", tuple(self.children))
        require(
            len({c.key for c in self.children}) == len(self.children), "duplicate key"
        )

    def __getitem__(self, key):
        for child in self.children:
            if child.key == key:
                return child
        raise KeyError(key)

    def __iter__(self):
        return iter(self.children)

    def parts(self):
        for child in self:
            for p in child.parts():
                yield replace(p, key=f"{self.key}/{p.key}")


class Building(Group):
    def floor(self, key):
        return self[key]


class Project(Group):
    def inventory(self):
        items = list(self.parts())
        require(len(items) == len({p.key for p in items}), "duplicate full path")
        return {p.key: p for p in items}
