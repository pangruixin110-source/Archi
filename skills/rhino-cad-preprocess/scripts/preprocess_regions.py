from collections import defaultdict
import collections, math
import numpy as np
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import make_valid, set_precision
from scipy.spatial import cKDTree


def polys(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [p for child in getattr(g, "geoms", []) for p in polys(child)]


def clean(g):
    return set_precision(make_valid(g), 0.000001)


class RegionAlignment:
    def __init__(self, phase, limits):
        self.phase = tuple(phase)
        self.limits = tuple(limits)

    def apply(self, regions, protected_points):
        phase = self.phase
        limits = self.limits
        """Return corrected planar regions and audit, without document or file writes.
        Regions are valid Shapely polygonal wall/window/door material/opening regions.
        Analytic curves must be carried separately; protected_points freeze their sampled vertices.
        This verified version supports only the explicitly confirmed (5mm,5deg,5%) policy.
        """
        if tuple(limits) != (5.0, 5.0, 0.05):
            raise ValueError(
                "This implementation is validated only for 5mm/5deg/5%; revise and validate for another policy"
            )
        raw = {k: clean(v) for k, v in regions.items()}
        if set(raw) != {"wall", "window", "door"}:
            raise ValueError("Expected wall, window, door regions")
        if not all(g.is_valid for g in raw.values()):
            raise ValueError("Invalid material region")
        base = list(phase)
        nodes = {}
        incident = collections.defaultdict(list)
        for role, g in raw.items():
            for p in polys(g):
                for r in [p.exterior, *p.interiors]:
                    cs = list(r.coords)
                    for a, b in zip(cs, cs[1:]):
                        a = tuple(a)
                        b = tuple(b)
                        dx = b[0] - a[0]
                        dy = b[1] - a[1]
                        l = math.hypot(dx, dy)
                        typ = (
                            "h"
                            if abs(dy) <= 0.02
                            else "v"
                            if abs(dx) <= 0.02
                            else "slant"
                        )
                        if l > 1e-12:
                            incident[a].append((typ, role))
                            incident[b].append((typ, role))
        # User-confirmed error limits: coordinate displacement 5mm, angle 5deg, dimensional error 5%.
        # Coordinate equalities are solved jointly so neighboring classes use identical vertices.
        keys = list(incident)
        ix = {p: i for i, p in enumerate(keys)}
        parents = [list(range(len(keys))) for _ in range(2)]

        def find(k, i):
            while parents[k][i] != i:
                parents[k][i] = parents[k][parents[k][i]]
                i = parents[k][i]
            return i

        def merge(k, a, b):
            aa = find(k, ix[a])
            bb = find(k, ix[b])
            parents[k][bb] = aa

        axis_candidates = []
        for role, g in raw.items():
            for p in polys(g):
                for r in [p.exterior, *p.interiors]:
                    cs = list(r.coords)
                    for a, b in zip(cs, cs[1:]):
                        dx = b[0] - a[0]
                        dy = b[1] - a[1]
                        length = math.hypot(dx, dy)
                        if length <= 1e-8:
                            continue
                        transverse = min(abs(dx), abs(dy))
                        angle = math.degrees(
                            math.atan2(transverse, max(abs(dx), abs(dy)))
                        )
                        if (
                            transverse <= limits[0]
                            and angle <= limits[1]
                            and transverse / length <= limits[2]
                        ):
                            k = 1 if abs(dx) >= abs(dy) else 0
                            merge(k, tuple(a), tuple(b))
                            axis_candidates.append(
                                (role, tuple(a), tuple(b), angle, transverse)
                            )
        nodes = {p: list(p) for p in keys}
        axis_groups_rejected = 0
        for k in range(2):
            groups = collections.defaultdict(list)
            for i, p in enumerate(keys):
                groups[find(k, i)].append(p)
            for group in groups.values():
                values = [p[k] for p in group]
                center = float(np.median(values))
                value = base[k] + round(center - base[k])
                if max(abs(value - v) for v in values) > 5:
                    axis_groups_rejected += 1
                    continue
                for p in group:
                    nodes[p][k] = value
        # Preserve any source edge whose local move would exceed the confirmed length/angle limits.
        for iteration in range(5):
            reverted = 0
            for role, g in raw.items():
                for p in polys(g):
                    for r in [p.exterior, *p.interiors]:
                        cs = list(r.coords)
                        for a, b in zip(cs, cs[1:]):
                            aa = nodes[tuple(a)]
                            bb = nodes[tuple(b)]
                            l = math.dist(a, b)
                            nl = math.dist(aa, bb)
                            if l < 1:
                                continue  # sub-mm drafting tails are separately checked by whole-envelope topology.
                            v = (b[0] - a[0], b[1] - a[1])
                            nv = (bb[0] - aa[0], bb[1] - aa[1])
                            ang = (
                                math.degrees(
                                    math.acos(
                                        max(
                                            -1,
                                            min(
                                                1,
                                                sum(x * y for x, y in zip(v, nv))
                                                / (l * nl),
                                            ),
                                        )
                                    )
                                )
                                if nl > 1e-9
                                else 180
                            )
                            if (
                                abs(nl - l) > 5
                                or abs(nl - l) / l > 0.05
                                or ang > 5
                                or max(math.dist(a, aa), math.dist(b, bb)) > 5
                            ):
                                for q in [tuple(a), tuple(b)]:
                                    if nodes[q] != list(q):
                                        nodes[q] = list(q)
                                        reverted += 1
            if not reverted:
                break
        for p in protected_points:
            if tuple(p) in nodes:
                nodes[tuple(p)] = list(p)
        # Reject coordinate changes that collapse small original features; roll back shared nodes consistently.
        rollback = []
        for iteration in range(10):
            bad = []
            for role, g in raw.items():
                for p in polys(g):

                    def rr(r):
                        return [nodes.get(tuple(q), list(q)) for q in r.coords]

                    q = make_valid(
                        Polygon(rr(p.exterior), [rr(h) for h in p.interiors])
                    )
                    if (
                        q.geom_type != "Polygon"
                        or q.hausdorff_distance(p) > 5
                        or len(q.interiors) != len(p.interiors)
                    ):
                        bad.append((role, p))
            if not bad:
                break
            changed = 0
            for role, p in bad:
                for r in [p.exterior, *p.interiors]:
                    for a in r.coords:
                        if nodes.get(tuple(a)) != list(a):
                            nodes[tuple(a)] = list(a)
                            changed += 1
            rollback.append(
                {
                    "iteration": iteration,
                    "regions": len(bad),
                    "vertices_reverted": changed,
                }
            )
            if not changed:
                break
        moved = [
            {"from": list(a), "to": b, "distance_mm": math.dist(a, b)}
            for a, b in nodes.items()
            if math.dist(a, b) > 1e-8
        ]

        def mapped(g):
            out = []
            for p in polys(g):

                def rr(r):
                    return [nodes.get(tuple(q), list(q)) for q in r.coords]

                q = Polygon(rr(p.exterior), [rr(h) for h in p.interiors])
                q = make_valid(q)
                out.extend(polys(q))
            return clean(unary_union(out))

        original_envelope = unary_union(list(raw.values()))
        for iteration in range(8):
            snapped = {k: mapped(g) for k, g in raw.items()}
            candidate = unary_union(list(snapped.values()))
            if original_envelope.buffer(5).covers(candidate) and candidate.buffer(
                5
            ).covers(original_envelope):
                break
            badpoints = []
            for aa, bb in [
                (original_envelope, candidate),
                (candidate, original_envelope),
            ]:
                for p in polys(aa):
                    for ring in [p.exterior, *p.interiors]:
                        for xy in ring.coords:
                            if Point(xy).distance(bb.boundary) > 5:
                                badpoints.append(xy)
            changed = 0
            if badpoints:
                tree = cKDTree(badpoints)
                for a, b in nodes.items():
                    if tree.query(a)[0] < 250 and math.dist(a, b) > 1e-8:
                        nodes[a] = list(a)
                        changed += 1
            rollback.append(
                {
                    "global_iteration": iteration,
                    "bad_boundary_points": len(badpoints),
                    "vertices_reverted": changed,
                }
            )
            if not changed:
                break
        snapped = {k: mapped(g) for k, g in raw.items()}
        moved = [
            {"from": list(a), "to": b, "distance_mm": math.dist(a, b)}
            for a, b in nodes.items()
            if math.dist(a, b) > 1e-8
        ]

        # Door and window regions describe through-openings, not symbol arcs or material filling.
        # Common boundaries are required for continuity; disjointness applies to region interiors/area.
        door = snapped["door"]
        window = clean(snapped["window"].difference(door))
        envelope = clean(unary_union(list(snapped.values())))
        wall = clean(envelope.difference(unary_union([door, window])))
        final = {"wall": wall, "window": window, "door": door}
        # Collapse only redundant collinear vertices; no slanted/curved contour approximation.
        final = {
            k: clean(g.simplify(0, preserve_topology=True)) for k, g in final.items()
        }
        union = clean(unary_union(list(final.values())))
        if union.symmetric_difference(envelope).area >= 0.01:
            raise ValueError("partition coverage")
        if not all(g.is_valid for g in final.values()):
            raise ValueError("invalid corrected shape")
        pairs = {
            a + "-" + b: {
                "overlap_area_mm2": final[a].intersection(final[b]).area,
                "shared_boundary_mm": final[a]
                .boundary.intersection(final[b].boundary)
                .length,
            }
            for a, b in [("wall", "window"), ("wall", "door"), ("door", "window")]
        }
        if not all(q["overlap_area_mm2"] < 0.001 for q in pairs.values()):
            raise ValueError("overlapping regions")
        # Compare disconnected envelope components; don't bridge real detached wall systems.
        oldunion = clean(unary_union(list(raw.values())))
        components = []
        for i, p in enumerate(polys(union)):
            nearest = min(
                ((p.distance(q), j) for j, q in enumerate(polys(union)) if j != i),
                default=(None, -1),
            )
            components.append(
                {
                    "component": i + 1,
                    "area_m2": p.area / 1e6,
                    "nearest_component": nearest[1] + 1,
                    "nearest_gap_mm": nearest[0],
                    "bbox": list(p.bounds),
                }
            )
        correction_checks = []
        submm_edges = []
        for role, g in raw.items():
            for p in polys(g):
                for r in [p.exterior, *p.interiors]:
                    cs = list(r.coords)
                    for a, b in zip(cs, cs[1:]):
                        aa = nodes[tuple(a)]
                        bb = nodes[tuple(b)]
                        length = math.dist(a, b)
                        newlength = math.dist(aa, bb)
                        if length < 1:
                            submm_edges.append(
                                {
                                    "role": role,
                                    "original_length_mm": length,
                                    "new_length_mm": newlength,
                                }
                            )
                            continue
                        cos = (
                            (
                                (b[0] - a[0]) * (bb[0] - aa[0])
                                + (b[1] - a[1]) * (bb[1] - aa[1])
                            )
                            / (length * newlength)
                            if newlength
                            else -1
                        )
                        ang = math.degrees(math.acos(max(-1, min(1, cos))))
                        correction_checks.append(
                            {
                                "length_change_mm": abs(length - newlength),
                                "relative_change": abs(length - newlength) / length,
                                "angle_change_deg": ang,
                            }
                        )
        if not all(
            c["length_change_mm"] <= 5.000001
            and c["relative_change"] <= 0.050001
            and c["angle_change_deg"] <= 5.000001
            for c in correction_checks
        ):
            raise ValueError("correction outside policy")
        stats = {}
        for role, g in final.items():
            ne = 0
            na = 0
            normal = 0
            for p in polys(g):
                for ring in [p.exterior, *p.interiors]:
                    cs = list(ring.coords)
                    for a, b in zip(cs, cs[1:]):
                        length = math.dist(a, b)
                        angle = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 90
                        error = min(angle, 90 - angle)
                        if abs(length - round(length)) > 0.01:
                            ne += 1
                            if error <= 5:
                                na += 1
                            else:
                                normal += 1
            stats[role] = {
                "regions": len(polys(g)),
                "area_mm2": g.area,
                "noninteger_edges": ne,
                "near_orthogonal_noninteger": na,
                "normal_oblique_noninteger": normal,
            }
        audit = {
            "thresholds": {"displacement_mm": 5, "angle_deg": 5, "relative": 0.05},
            "moved_vertices": len(moved),
            "max_displacement_mm": max((r["distance_mm"] for r in moved), default=0),
            "statistics": stats,
            "post_partition": pairs,
            "components_before": len(polys(oldunion)),
            "components_after": len(polys(union)),
            "rounding_rollbacks": rollback,
            "correction_maxima": {
                k: max(c[k] for c in correction_checks) for k in correction_checks[0]
            }
            if correction_checks
            else {},
            "submillimeter_edges": submm_edges,
            "partition_gap_area_mm2": union.symmetric_difference(envelope).area,
            "protected_arc_points": len(protected_points),
        }
        return final, audit, moved


def preprocess(regions, phase, protected_points=(), limits=(5.0, 5.0, 0.05)):
    return RegionAlignment(phase, limits).apply(regions, protected_points)
