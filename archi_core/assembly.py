"""Resolved storey assemblies. No project identifiers or Rhino runtime required."""

from dataclasses import dataclass, asdict
from math import dist, isclose, isfinite
from .bay import check
from .junction import inset_end
from .linkage import compile_graph


@dataclass(frozen=True)
class Flight:
    start: tuple
    end: tuple
    width: float
    count: int
    length: float
    rise: float
    z: float

    def __post_init__(self):
        if (
            not isclose(dist(self.start, self.end), self.length, abs_tol=0.002)
            or min(self.count, self.length, self.rise, self.width) <= 0
        ):
            raise ValueError("invalid flight")

    def axis(self, side, inset):
        u, v = [(b - a) / self.length for a, b in zip(self.start, self.end)]
        off = side * (self.width / 2 - inset)
        x, y = self.start
        X, Y = self.end
        z = self.z + 900
        return (
            u,
            v,
            [x - v * off, y + u * off, z + self.rise],
            [X - v * off, Y + u * off, z + self.count * self.rise],
        )


@dataclass(frozen=True)
class Landing:
    xy: tuple
    z: float

    def depth(self):
        from shapely import Polygon

        p = list(Polygon(self.xy).minimum_rotated_rectangle.exterior.coords)
        return min(dist(a, b) for a, b in zip(p, p[1:]))


@dataclass(frozen=True)
class Stair:
    legs: tuple
    landings: tuple
    inset: float = 50
    retreat: float = 0

    @classmethod
    def resolve(cls, profile, base, height, **settings):
        rows = profile["legs"]
        rise = height / sum(l["count"] for l in rows)
        legs = []
        pads = []
        if len(profile["landings"]) != len(rows) - 1:
            raise ValueError("landing count")
        for i, l in enumerate(rows):
            legs.append(
                Flight(
                    tuple(l["start"]),
                    tuple(l["end"]),
                    l["width"],
                    l["count"],
                    l["length"],
                    rise,
                    base,
                )
            )
            base += l["count"] * rise
            if i < len(rows) - 1:
                pads.append(
                    Landing(tuple(map(tuple, profile["landings"][i]["xy"])), base)
                )
        return cls(tuple(legs), tuple(pads), **settings)

    def payload(self, goings):
        counts = [l.count for l in self.legs]
        return dict(
            legs=list(map(asdict, self.legs)),
            landings=list(map(asdict, self.landings)),
            counts=counts,
            total=sum(counts),
            rise=self.legs[0].rise,
            goings=goings,
        )

    def rules(self, goings, turn):
        return check(
            [l.count for l in self.legs],
            self.legs[0].rise,
            goings,
            [l.width for l in self.legs],
            min(p.depth() for p in self.landings),
            turn,
            inset=self.inset,
        )

    def rail(self, side):
        path = []
        for leg in self.legs:
            u, v, start, end = leg.axis(side, self.inset)
            if path:
                prev = path[-1]
                if abs((prev[0] - start[0]) * u + (prev[1] - start[1]) * v) < 0.1:
                    reach = min(600, dist(prev[:2], start[:2]) * 0.5)
                    path.extend(
                        [
                            [prev[0] - reach * u, prev[1] - reach * v, leg.z + 900],
                            [start[0] - reach * u, start[1] - reach * v, start[2]],
                        ]
                    )
            path.extend([start, end])
        if self.retreat:
            for end in (0, -1):
                path = inset_end(path, end, self.retreat)
        return path

    def rails(self, ids):
        if len(ids) not in (2, 3):
            raise ValueError("rail count")
        left, right = self.rail(-1), self.rail(1)
        if len(ids) == 2:
            return dict(zip(ids, [left, right]))
        i = len(right) // 2
        mid = [(a + b) / 2 for a, b in zip(right[i - 1], right[i])]
        return dict(zip(ids, [left, right[:i] + [mid], [mid] + right[i:]]))


@dataclass(frozen=True)
class Change:
    stacks: dict
    target: str
    upper: str
    delta: float

    def compile(self, records, bindings):
        graph = compile_graph(
            records, self.stacks, self.target, self.upper, self.delta, bindings
        )
        if graph["jobs"].keys() != bindings.keys():
            raise ValueError("unreachable binding")
        return graph


@dataclass(frozen=True)
class Evidence:
    cores: tuple
    floors: tuple
    connection_count: int
    lower_count: int

    def complete(self, joints, connection, lower):
        if not self.cores or not self.floors:
            return False
        for key, keys in [
            ("seats", self.cores),
            ("upper", self.cores),
            ("routes", self.floors),
        ]:
            if set(joints.get(key, {})) != set(keys):
                return False
        for rows in joints["upper"].values():
            if len(rows) != 3 or any(
                len(p) != 2 or not all(map(isfinite, p)) for p in rows
            ):
                return False
        return all(
            n > 0 and len(rows) == n and all(len(r) == 3 and r[2] is None for r in rows)
            for rows, n in [
                (connection, self.connection_count),
                (lower, self.lower_count),
            ]
        )

    def coverage(self, joints, connection, lower):
        required = {"seats": self.cores, "upper": self.cores, "routes": self.floors}
        return dict(
            expected=required,
            observed={k: sorted(joints.get(k, {})) for k in required},
            missing={
                k: sorted(set(ids) - joints.get(k, {}).keys())
                for k, ids in required.items()
            },
            probes={
                "connection": [len(connection), self.connection_count],
                "lower": [len(lower), self.lower_count],
            },
            complete=self.complete(joints, connection, lower),
        )


@dataclass(frozen=True)
class Assessment:
    tests: dict
    coverage: dict
    contacts_ok: bool
    arrival_clear: bool

    def result(self):
        local = ("tolerance", "walk_width", "clearance", "joints", "identity")
        required = local + ("swing", "egress", "occupancy", "structure")
        eligible = (
            self.contacts_ok
            and self.coverage["complete"]
            and all(self.tests.get(k) is True for k in local)
        )
        return dict(
            eligible=eligible,
            whole=eligible
            and self.arrival_clear
            and all(self.tests.get(k) is True for k in required),
            unknown=[k for k in required if self.tests.get(k) is None],
            coverage=self.coverage,
        )
