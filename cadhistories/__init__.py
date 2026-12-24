"""Reads the designs in this repository. Needs only the Python standard library.

    from cadhistories import load
    for design in load("whucad"):
        print(design["id"], len(design["steps"]), design["volume"])
"""
import gzip
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOLEANS = ("join", "cut", "intersect")


def load(source=None, root=ROOT):
    """Yields every design, or those of one source: "own", "whucad", "fusion360" or, once fetched, "deepcad"."""
    files = sorted((Path(root) / "designs").glob("*/*.jsonl*"))
    if source is not None:
        files = [f for f in files if f.parent.name == source]
        if not files:
            raise FileNotFoundError(f"no designs for {source!r}" + (": run tools/fetch_deepcad.py" if source == "deepcad" else ""))
    for file in files:
        opener = gzip.open if file.suffix == ".gz" else open
        with opener(file, "rt", encoding="utf-8") as lines:
            for line in lines:
                yield json.loads(line)


def segments(loop):
    """The curves of a loop with both ends: ("line", a, b), ("arc", a, b, centre, ccw) or ("circle", centre, radius)."""
    for i, c in enumerate(loop):
        if c[0] == "circle":
            yield "circle", (c[1], c[2]), c[3]
            continue
        a, after = (c[1], c[2]), loop[(i + 1) % len(loop)]
        b = (after[1], after[2])
        yield ("line", a, b) if c[0] == "line" else ("arc", a, b, (c[3], c[4]), c[5])


def problems(design):
    """What is malformed in a design, as a list of messages. An empty list means that it follows docs/format.md."""
    out = []

    def check(ok, message):
        if not ok:
            out.append(message)

    def numbers(values, n):
        return len(values) == n and all(isinstance(v, (int, float)) and math.isfinite(v) for v in values)

    for key in ("id", "source", "license", "steps", "volume", "area", "checked_by"):
        check(key in design, f"no {key}")
    if out:
        return out
    check(design["id"].startswith(design["source"] + "/"), "the id does not start with the source")
    check(len(design["steps"]) > 0, "no steps")
    check((design["volume"] is None) == (not design["checked_by"]), "volume and checked_by do not go together")
    for i, s in enumerate(design["steps"]):
        at, op = f"step {i}: ", s["op"]
        if op in ("fillet", "chamfer", "shell"):
            check(i > 0, at + "nothing to work on yet")
            size, points = {"fillet": ("radius", "edges"), "chamfer": ("distance", "edges"), "shell": ("thickness", "open_faces")}[op]
            check(s[size] > 0, at + f"{size} is not positive")
            check(s[points] == "all" and op != "shell" or all(numbers(p, 3) for p in s[points]), at + f"bad {points}")
            continue
        check(s["boolean"] in BOOLEANS, at + "unknown boolean")
        check(i > 0 or s["boolean"] == "join", at + "the first step must be a join")
        x, y, z = (s["plane"][k] for k in "xyz")
        check(all(numbers(v, 3) for v in (s["plane"]["origin"], x, y, z)), at + "bad plane")
        cross = [x[(k + 1) % 3] * y[(k + 2) % 3] - x[(k + 2) % 3] * y[(k + 1) % 3] for k in range(3)]
        check(max(abs(a - b) for a, b in zip(cross, z)) < 1e-5, at + "plane is not right-handed and orthonormal")
        if op == "extrude":
            check(s["from"] < s["to"], at + "from is not below to")
        elif op == "revolve":
            check(numbers(s["axis_point"], 3) and numbers(s["axis_direction"], 3), at + "bad axis")
        elif op == "bezier_block":
            check(numbers(s["size"], 2) and numbers(s["heights"], 16), at + "bad surface")
            continue
        else:
            check(False, at + f"unknown op {op}")
            continue
        check(len(s["profiles"]) > 0, at + "no profile")
        for loop in (loop for profile in s["profiles"] for loop in profile):
            check(len(loop) > 1 or loop and loop[0][0] == "circle", at + "open loop")
            for c in segments(loop):
                if c[0] == "circle":
                    check(c[2] > 0, at + "circle without a radius")
                elif c[0] == "arc":
                    a, b = math.dist(c[1], c[3]), math.dist(c[2], c[3])
                    check(a > 0 and abs(a - b) <= 1e-6 * max(a, b, 1), at + "arc whose ends are not equally far from its centre")
    return out
