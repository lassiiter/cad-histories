"""Turns the short text programs our converters write into the steps of docs/format.md."""


def steps(text):
    """`text`: a number of steps, then for each `[prism|turn] join|cut|common`, a plane, a range or an axis, and profiles,
    or `round|bevel|shell`, a size and points. `v@k` marks a value as a dimension, which is dropped here."""
    words = iter(text.split())
    count = lambda: int(next(words))
    number = lambda: float(next(words).split("@")[0]) + 0.0
    vector = lambda n: [number() for _ in range(n)]
    out = []
    for _ in range(count()):
        kind = next(words)
        if kind in ("round", "bevel", "shell"):
            size, n = number(), count()
            points = [vector(4 if kind == "bevel" else 3)[:3] for _ in range(n)]
            op, a, b = {"round": ("fillet", "radius", "edges"), "bevel": ("chamfer", "distance", "edges"),
                        "shell": ("shell", "thickness", "open_faces")}[kind]
            out.append({"op": op, a: size, b: points})
            continue
        boolean = next(words) if kind in ("prism", "turn") else kind
        step = {"op": "revolve" if kind == "turn" else "extrude", "boolean": "intersect" if boolean == "common" else boolean,
                "plane": {"origin": vector(3), "x": vector(3), "y": vector(3), "z": vector(3)}}
        if kind == "turn":
            step["axis_point"], step["axis_direction"] = vector(3), vector(3)
        else:
            step["from"], step["to"] = sorted(vector(2))
        step["profiles"] = [[[curve(words, number) for _ in range(count())] for _ in range(count())] for _ in range(count())]
        out.append(step)
    return out


def curve(words, number):
    kind = next(words)
    if kind == "L":
        return ["line", number(), number()]
    if kind == "C":
        return ["circle", number(), number(), number()]
    if kind == "A":
        return ["arc", number(), number(), number(), number(), next(words) in ("1", "1.0", "True")]
    raise ValueError(f"unknown curve {kind}")
