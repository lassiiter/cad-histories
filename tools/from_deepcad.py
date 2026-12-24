"""Turns a DeepCAD construction sequence (its JSON) into the short text program that tokens.py reads.

What it settles, because the files leave it open:
- Arc angles run counterclockwise in the sketch from the reference vector. The stored normal is in world axes and is not used.
- Every loop is marked as outer, so the largest one of a profile is taken as the outer one.
- An arc's centre is moved onto the perpendicular bisector of its ends, so that both ends are equally far from it.
- New bodies are united with what is there. An extrusion from several sketches becomes several steps.
- The part is scaled so that the box stored in the file has a diagonal of 100.

`v@k` marks the values that belong to one dimension: 0 for the sketch size, the others for lengths and radii.
"""
import math

class Skip(Exception):
    pass

def xyz(p):
    return [p["x"], p["y"], p["z"]]

def xy(p):
    return (p["x"], p["y"])

def d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def curve(c):
    t = c["type"]
    if t == "Line3D":
        return ["L", xy(c["start_point"]), xy(c["end_point"])]
    if t == "Circle3D":
        return ["C", xy(c["center_point"]), c["radius"]]
    if t == "Arc3D":
        a, b, m = xy(c["start_point"]), xy(c["end_point"]), xy(c["center_point"])
        # Angles run counterclockwise in the sketch from the reference vector, whatever the
        # stored normal says (it is in world axes). The ends confirm it for each arc.
        ref = c["reference_vector"]
        base = math.atan2(ref["y"], ref["x"])
        e = 1e-3 * c["radius"] + 1e-9
        for s in (1, -1):
            at = lambda w: (m[0] + c["radius"] * math.cos(base + s * w), m[1] + c["radius"] * math.sin(base + s * w))
            p, q = at(c["start_angle"]), at(c["end_angle"])
            on, back = max(d(p, a), d(q, b)), max(d(p, b), d(q, a))
            if min(on, back) < e:  # both can be, on a very short arc
                ccw = (s > 0) == (on <= back)
                break
        else:
            raise Skip("arc angles contradict its ends")
        return ["A", a, b, m, ccw]
    raise Skip("curve " + t)

def reach(cs):
    """Area of the box around a loop. The outer loop of a profile has the largest."""
    pts = []
    for i, c in enumerate(cs):
        if c[0] == "L":
            pts.append(c[1])
            continue
        m, r = (c[1], c[2]) if c[0] == "C" else (c[2], d(c[1], c[2]))
        a, b = (0, 2 * math.pi) if c[0] == "C" else (math.atan2(p[1] - m[1], p[0] - m[0]) for p in (c[1], cs[(i + 1) % len(cs)][1]))
        if c[0] == "A" and not c[3]:
            a, b = b, a
        w = (b - a) % (2 * math.pi) or 2 * math.pi
        pts += [(m[0] + r * math.cos(a + w * k / 64), m[1] + r * math.sin(a + w * k / 64)) for k in range(65)]
    x, y = zip(*pts)
    return (max(x) - min(x)) * (max(y) - min(y))

def loop(curves, tol):
    cs = [curve(c) for c in curves]
    if len(cs) == 1 and cs[0][0] == "C":
        return cs
    if any(c[0] == "C" for c in cs):
        raise Skip("circle inside an open loop")
    flip = lambda c: [c[0], c[2], c[1]] + ([c[3], not c[4]] if c[0] == "A" else [])
    left = [c for c in cs if c[0] == "A" or d(c[1], c[2]) > tol]
    out = [left.pop(0)]
    while left:
        end = out[-1][2]
        k = min(range(len(left)), key=lambda i: min(d(end, left[i][1]), d(end, left[i][2])))
        c = left.pop(k)
        if d(end, c[2]) < d(end, c[1]):
            c = flip(c)
        if d(end, c[1]) > tol:
            if len(out) == 1 and d(out[0][1], c[1]) <= tol or d(out[0][1], c[2]) <= tol and len(out) == 1:
                out[0] = flip(out[0]); left.append(c); continue
            raise Skip("loop is open")
        out.append(c)
    if d(out[-1][2], out[0][1]) > tol:
        raise Skip("loop is open")
    # Each curve starts where it says and ends where the next one starts. An arc's centre is
    # moved onto the perpendicular bisector of its ends, so that the arc is exact.
    n = len(out)
    res = []
    for i, c in enumerate(out):
        a, b = c[1], out[(i + 1) % n][1]
        if c[0] == "L":
            res.append(["L", a])
        else:
            m, h = c[3], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            u = (b[0] - a[0], b[1] - a[1]); l = u[0] ** 2 + u[1] ** 2
            if l > 0:
                t = ((m[0] - h[0]) * u[0] + (m[1] - h[1]) * u[1]) / l
                m = (m[0] - t * u[0], m[1] - t * u[1])
            res.append(["A", a, m, c[4]])
    return res

OPS = {"NewBodyFeatureOperation": "join", "JoinFeatureOperation": "join",
       "CutFeatureOperation": "cut", "IntersectFeatureOperation": "common"}

def convert(data, size=100.0, shared=True):
    """(tokens, number of parameters, scale, statistics). Scaled so that the finished part's box
    has a diagonal of `size`, because two of the kernels use fixed tolerances."""
    box = data["properties"]["bounding_box"]
    lo, hi = xyz(box["min_point"]), xyz(box["max_point"])
    diag = math.dist(lo, hi)
    if not diag > 0:
        raise Skip("empty box")
    k = size / diag
    par = {}
    def num(v, kind=None):
        v = v * k
        if kind is None:
            return repr(v)
        if kind == "s":
            return f"{v!r}@0"
        # Equal lengths are one dimension, unless asked otherwise.
        key = (kind, round(abs(v), 6)) if shared else (kind, len(par))
        par.setdefault(key, len(par) + 1)
        return f"{v!r}@{par[key]}"
    ents = data["entities"]
    steps = []
    kinds = {"curves": 0, "arcs": 0, "circles": 0, "profiles": 0}
    def step(e, sk, ids):
        f = sk["transform"]
        x, y, z = xyz(f["x_axis"]), xyz(f["y_axis"]), xyz(f["z_axis"])
        det = sum(z[i] * (x[(i + 1) % 3] * y[(i + 2) % 3] - x[(i + 2) % 3] * y[(i + 1) % 3]) for i in range(3))
        if abs(det - 1) > 1e-6:
            raise Skip("left-handed or skewed sketch")
        for a in ("extent_one", "extent_two"):
            if a in e and (e[a].get("taper_angle") or {}).get("value", 0):
                raise Skip("tapered extrusion")
        if "distance" not in e["extent_one"]:
            raise Skip("extent without a distance")
        one = e["extent_one"]["distance"]["value"]
        start = 0.0
        if e["start_extent"]["type"] == "OffsetStartDefinition":
            start = e["start_extent"]["offset"]["value"]
        elif e["start_extent"]["type"] != "ProfilePlaneStartDefinition":
            raise Skip("start " + e["start_extent"]["type"])
        t = e["extent_type"]
        if t == "OneSideFeatureExtentType":
            lo_, hi_ = "0", num(one, "d")
        elif t == "SymmetricFeatureExtentType":
            lo_, hi_ = num(-one, "d"), num(one, "d")
        elif t == "TwoSidesFeatureExtentType":
            lo_, hi_ = num(-e["extent_two"]["distance"]["value"], "d"), num(one, "d")
        else:
            raise Skip("extent " + t)
        if float(lo_.split("@")[0]) == float(hi_.split("@")[0]):
            raise Skip("extrusion without length")
        o = [a + start * b for a, b in zip(xyz(f["origin"]), z)]
        out = [OPS[e["operation"]] if steps else "join"] + [num(v) for v in o]
        out += [repr(v) for v in x + y + z] + [lo_, hi_, str(len(ids))]
        for i in ids:
            kinds["profiles"] += 1
            loops = sk["profiles"][i]["loops"]
            # DeepCAD marks every loop as outer, so the largest is taken.
            loops = sorted((loop(l["profile_curves"], 1e-6 * diag) for l in loops), key=reach, reverse=True)
            out.append(str(len(loops)))
            for cs in loops:
                out.append(str(len(cs)))
                for c in cs:
                    kinds["curves"] += 1
                    if c[0] == "L":
                        out += ["L", num(c[1][0], "s"), num(c[1][1], "s")]
                    elif c[0] == "A":
                        kinds["arcs"] += 1
                        out += ["A", *(num(v, "s") for v in (*c[1], *c[2])), str(int(c[3]))]
                    else:
                        kinds["circles"] += 1
                        out += ["C", num(c[1][0], "s"), num(c[1][1], "s"), num(c[2], "r")]
        steps.append(" ".join(out))

    for item in data["sequence"]:
        if item["type"] != "ExtrudeFeature":
            continue
        e = ents[item["entity"]]
        groups = {}
        for p in e["profiles"]:
            groups.setdefault(p["sketch"], []).append(p["profile"])
        if len(groups) != 1 and OPS[e["operation"]] == "common":
            raise Skip("intersection with several sketches")
        # A step has one sketch plane, so an extrusion from several sketches is several steps.
        for sk, ids in groups.items():
            step(e, ents[sk], ids)
    if not steps:
        raise Skip("no extrusion")
    kinds["steps"] = len(steps)
    return f"{len(steps)} " + " ".join(steps), len(par) + 1, k, kinds
