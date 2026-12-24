"""The volume of a design from its drawing, without any CAD kernel.

Works where every step is an extrusion along one common direction. The part is then a stack of slabs, each with a constant
section, and a section's area is the integral of the length that vertical lines have inside it. Between the ends, crossings and
turning points of the curves that length is smooth, so Gauss quadrature gives it to about ten digits.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadhistories import segments


def rule(n):
    """Points and weights on 0 to 1, crowded at both ends, where a circle's height has a square root."""
    x, w = np.polynomial.legendre.leggauss(n)
    t = (x + 1) / 2
    return t * t * (3 - 2 * t), w * 3 * t * (1 - t)


def curves(steps):
    """All curves in one plane: rows of (step, profile, is_arc, ax, ay, bx, by, cx, cy, r, start, sweep), and each step's range."""
    z = np.array(steps[0]["plane"]["z"])
    x = np.array(steps[0]["plane"]["x"])
    y = np.cross(z, x)
    rows, ranges, profile = [], [], 0
    for i, s in enumerate(steps):
        if s["op"] != "extrude":
            return None
        p = s["plane"]
        way = float(np.dot(p["z"], z))
        if abs(abs(way) - 1) > 1e-12:
            return None
        o, u, v = (np.array(p[k]) for k in ("origin", "x", "y"))
        h = float(o @ z)
        ranges.append(tuple(sorted((h + way * s["from"], h + way * s["to"]))))
        put = lambda q: (float((o + q[0] * u + q[1] * v) @ x), float((o + q[0] * u + q[1] * v) @ y))
        for loops in s["profiles"]:
            for loop in loops:
                for c in segments(loop):
                    if c[0] == "line":
                        rows.append((i, profile, 0, *put(c[1]), *put(c[2]), 0, 0, 0, 0, 0))
                    elif c[0] == "circle":
                        m = put(c[1])
                        rows.append((i, profile, 1, m[0] + c[2], m[1], m[0] + c[2], m[1], *m, c[2], 0, 2 * math.pi))
                    else:
                        a, b, m, ccw = put(c[1]), put(c[2]), put(c[3]), c[4] == (way > 0)
                        start, end = (math.atan2(q[1] - m[1], q[0] - m[0]) for q in (a, b))
                        sweep = (end - start) % (2 * math.pi) if ccw else -((start - end) % (2 * math.pi))
                        rows.append((i, profile, 1, *a, *b, *m, math.dist(a, m), start, sweep))
            profile += 1
    return np.array(rows, float), ranges


def breaks(c):
    """Every x where the length inside can stop being smooth."""
    arc = c[:, 2] == 1
    out = [c[:, 3], c[:, 5], c[arc, 7] - c[arc, 9], c[arc, 7] + c[arc, 9]]
    low = np.where(arc, c[:, 7] - c[:, 9], np.minimum(c[:, 3], c[:, 5]))
    high = np.where(arc, c[:, 7] + c[:, 9], np.maximum(c[:, 3], c[:, 5]))
    i, j = np.triu_indices(len(c), 1)
    near = (low[i] <= high[j]) & (low[j] <= high[i])
    i, j = i[near], j[near]
    with np.errstate(all="ignore"):
        k = ~arc[i] & ~arc[j]
        p, q = c[i[k]], c[j[k]]
        d, e = p[:, 5:7] - p[:, 3:5], q[:, 5:7] - q[:, 3:5]
        g = q[:, 3:5] - p[:, 3:5]
        t = (g[:, 0] * e[:, 1] - g[:, 1] * e[:, 0]) / (d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0])
        out.append((p[:, 3] + t * d[:, 0])[(t > -1e-6) & (t < 1 + 1e-6)])
        k = arc[i] != arc[j]
        swap = arc[i[k]]
        p, q = c[np.where(swap, j[k], i[k])], c[np.where(swap, i[k], j[k])]
        d, f = p[:, 5:7] - p[:, 3:5], p[:, 3:5] - q[:, 7:9]
        a, b, m = (d * d).sum(1), (d * f).sum(1), (f * f).sum(1) - q[:, 9] ** 2
        root = np.sqrt(b * b - a * m)
        for t in ((-b - root) / a, (-b + root) / a):
            out.append((p[:, 3] + t * d[:, 0])[(t > -1e-6) & (t < 1 + 1e-6)])
        k = arc[i] & arc[j]
        p, q = c[i[k]], c[j[k]]
        g = q[:, 7:9] - p[:, 7:9]
        d = np.hypot(g[:, 0], g[:, 1])
        a = (d * d + p[:, 9] ** 2 - q[:, 9] ** 2) / (2 * d)
        h = np.sqrt(p[:, 9] ** 2 - a * a)
        out += [p[:, 7] + (a * g[:, 0] + s * h * g[:, 1]) / d for s in (-1, 1)]
    x = np.concatenate(out)
    x = np.unique(x[np.isfinite(x)])
    return x[(x >= min(c[:, 3].min(), low[arc].min(initial=np.inf))) & (x <= max(c[:, 3].max(), high[arc].max(initial=-np.inf)))]


def crossings(c, x):
    """Heights where the lines at x meet each curve, and which curve: arrays (line, curve, height)."""
    out = []
    line = np.flatnonzero(c[:, 2] == 0)
    if len(line):
        a, b = c[line, 3], c[line, 5]
        n, k = np.nonzero((a[None] > x[:, None]) != (b[None] > x[:, None]))
        l = c[line[k]]
        out.append((n, line[k], l[:, 4] + (x[n] - l[:, 3]) / (l[:, 5] - l[:, 3]) * (l[:, 6] - l[:, 4])))
    arc = np.flatnonzero(c[:, 2] == 1)
    if len(arc):
        n, k = np.nonzero(np.abs(x[:, None] - c[arc, 7][None]) < c[arc, 9][None])
        l = c[arc[k]]
        d = x[n] - l[:, 7]
        h = np.sqrt((l[:, 9] - d) * (l[:, 9] + d))
        for s in (-1, 1):
            turn = (np.arctan2(s * h, d) - l[:, 10]) * np.sign(l[:, 11]) % (2 * math.pi)
            on = turn < np.abs(l[:, 11])
            out.append((n[on], arc[k[on]], (l[:, 8] + s * h)[on]))
    return (np.concatenate(v) for v in zip(*out))


def area(c, steps, active, points):
    """The area of the section in which the steps in `active` are present, with so many points between breaks."""
    S, W = rule(points)
    c = c[np.isin(c[:, 0], active)]
    if not len(c):
        return 0.0
    ends = breaks(c)
    wide = np.diff(ends)
    keep = wide > 1e-13 * max(1.0, np.abs(ends).max())
    left, wide = ends[:-1][keep], wide[keep]
    total = 0.0
    chunk = max(1, 200000 // (len(c) * points))
    for k in range(0, len(left), chunk):
        x = (left[k:k + chunk, None] + wide[k:k + chunk, None] * S).ravel()
        w = (wide[k:k + chunk, None] * W).ravel()
        n, curve, h = crossings(c, x)
        order = np.lexsort((h, n))
        n, curve, h = n[order], curve[order], h[order]
        profile = c[curve, 1].astype(int)
        names, column = np.unique(profile, return_inverse=True)
        owner = {p: int(s) for s, p in zip(c[:, 0], c[:, 1].astype(int))}
        flips = np.zeros((len(h), len(names)), np.int32)
        flips[np.arange(len(h)), column] = 1
        count = np.cumsum(flips, 0)
        first = np.searchsorted(n, n)  # each line starts its own count, so a line through a corner spoils only itself
        inside = (count - count[first] + flips[first]) % 2 == 1
        solid = np.zeros(len(h), bool)
        for s in active:
            on = inside[:, [i for i, p in enumerate(names) if owner[p] == s]].any(1)
            way = steps[s]["boolean"]
            solid = solid | on if way == "join" else solid & ~on if way == "cut" else solid & on
        same = np.append(n[1:] == n[:-1], False)
        length = np.where(same, np.append(np.diff(h), 0), 0)
        total += float((np.where(solid, length, 0) * w[n]).sum())
    return total


def settle(measure):
    """Doubles the points until two results agree to 1e-10. Raises ArithmeticError if they never do."""
    old = measure(12)
    for n in (24, 48, 96, 192):
        new = measure(n)
        if abs(new - old) <= 1e-10 * max(abs(new), 1e-3):
            return new
        old = new
    raise ArithmeticError("the section's area does not settle")


def volume(design, most=400):
    """The volume, or None where this method does not apply or the design has more than `most` curves."""
    steps = design["steps"]
    if any(s["op"] != "extrude" for s in steps):
        return None
    if sum(len(loop) for s in steps for p in s["profiles"] for loop in p) > most:
        return None
    got = curves(steps)
    if got is None:
        return None
    c, ranges = got
    levels = sorted({h for r in ranges for h in r})
    total, known = 0.0, {}
    for low, high in zip(levels, levels[1:]):
        middle = (low + high) / 2
        active = []
        for s, (a, b) in enumerate(ranges):
            if a < middle < b:
                active.append(s)
            elif steps[s]["boolean"] == "intersect":
                active = []  # nothing outside an intersection's range is left
        if active:
            key = tuple(active)
            if key not in known:
                known[key] = settle(lambda n: area(c, steps, active, n))
            total += (high - low) * known[key]
    return total


if __name__ == "__main__":
    from cadhistories import load
    for d in load(sys.argv[1] if len(sys.argv) > 1 else None):
        v = volume(d)
        if v is not None and d["volume"]:
            print(d["id"], v, d["volume"], f"{abs(v / d['volume'] - 1):.1e}")
