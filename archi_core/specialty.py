"""Screening checks only. Geometry and numerical checks do not establish design capacity."""

from math import isfinite
from .assurance import beam_response


def passage(row, minimum=1100, height=2250):
    if (
        not row
        or row.get("hits") != []
        or row.get("miss") != []
        or row.get("samples", 0) < 1
    ):
        return False
    x, y, X, Y, z = row["bounds"]
    return (
        all(map(isfinite, (x, y, X, Y, z)))
        and min(X - x, Y - y) >= minimum
        and row.get("height", 0) >= height
    )


def uniform_response(span_mm, load=1.0, ei=1.0):
    """Unit line load check with consistent end moments replaced by mesh refinement."""
    if not all(isfinite(v) and v > 0 for v in (span_mm, load, ei)):
        raise ValueError("positive span and load required")
    length = span_mm / 1000
    analytic = [
        load * length / 2,
        load * length**2 / 8,
        5 * load * length**4 / (384 * ei),
    ]
    rows = []
    for n in (10, 20, 40):
        step = load * length / n
        calc = beam_response(length, [step / 2] + [step] * (n - 1) + [step / 2], ei)
        actual = [calc[k] for k in ("left", "M", "max_deflection")]
        errors = [abs(x / y - 1) for x, y in zip(actual, analytic)]
        rows.append(dict(n=n, relative=errors, balance=calc["equilibrium"]))
    return dict(
        analytical=analytic,
        mesh=rows,
        converged=max(rows[-1]["relative"]) < 0.001
        and rows[-1]["balance"] < 1e-6
        and rows[-1]["relative"][2] < rows[0]["relative"][2],
    )


def support_review(axes, paths, cores):
    if (
        not axes
        or not cores
        or set(paths) != set(cores)
        or len({a["core"] for a in axes}) != len(axes)
    ):
        raise ValueError("incomplete support inventory")
    rows = {}
    for a in axes:
        key = a["core"]
        if key not in paths or len(a["supports"]) != 2:
            raise ValueError("invalid axis")
        rows[key] = dict(
            response=uniform_response(a["span_mm"]),
            unknown_ends=a["supports"].count(None),
        )
    return dict(
        axes=rows,
        unverified=[
            k for k in cores if paths[k].get("verified_to_foundation") is not True
        ],
        numerical=all(v["response"]["converged"] for v in rows.values()),
        capacity=None,
    )
