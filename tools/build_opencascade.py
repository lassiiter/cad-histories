"""Example: builds the designs in Open CASCADE and compares volume and area with the references.

    pip install cadquery-ocp
    python tools/build_opencascade.py whucad --jobs 4 > answers.jsonl

To test another kernel, replace `build` and `measure`.
"""
import argparse
import json
import math
import queue
import subprocess
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadhistories import load, segments


def kernel():
    """The functions that build and measure a design in Open CASCADE, imported only where they are needed."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeVertex, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Transform
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepFilletAPI import BRepFilletAPI_MakeChamfer, BRepFilletAPI_MakeFillet
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepOffset import BRepOffset_Mode
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffsetShape, BRepOffsetAPI_MakeThickSolid
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakePrism, BRepPrimAPI_MakeRevol
    from OCP.collections import Array2_gp_Pnt, List_TopoDS_Shape
    from OCP.Geom import Geom_BezierSurface
    from OCP.GeomAbs import GeomAbs_JoinType
    from OCP.gp import gp_Ax1, gp_Ax2, gp_Ax3, gp_Circ, gp_Dir, gp_Pln, gp_Pnt, gp_Trsf, gp_Vec
    from OCP.GProp import GProp_GProps
    from OCP.ShapeFix import ShapeFix_Face
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def parts(shape, kind, cast):
        out, seen = [], TopExp_Explorer(shape, kind)
        while seen.More():
            e = cast(seen.Current())
            if not any(e.IsSame(o) for o in out):
                out.append(e)
            seen.Next()
        return out

    edges = lambda s: parts(s, TopAbs_ShapeEnum.TopAbs_EDGE, TopoDS.Edge)
    faces = lambda s: parts(s, TopAbs_ShapeEnum.TopAbs_FACE, TopoDS.Face)

    def nearest(items, point, size):
        v = BRepBuilderAPI_MakeVertex(gp_Pnt(*point)).Vertex()
        far = [BRepExtrema_DistShapeShape(e, v).Value() for e in items]
        k = min(range(len(far)), key=far.__getitem__)
        if far[k] > 1e-5 * size:
            raise RuntimeError("nothing at the chosen point")
        return items[k]

    def face(plane, loops, height):
        at = lambda p: gp_Pnt(*(plane["origin"][i] + p[0] * plane["x"][i] + p[1] * plane["y"][i] + height * plane["z"][i] for i in range(3)))
        z, x = gp_Dir(*plane["z"]), gp_Dir(*plane["x"])
        wires = []
        for loop in loops:
            wire = BRepBuilderAPI_MakeWire()
            for c in segments(loop):
                if c[0] == "circle":
                    e = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(at(c[1]), z, x), c[2]))
                elif c[0] == "line":
                    e = BRepBuilderAPI_MakeEdge(at(c[1]), at(c[2]))
                else:
                    e = BRepBuilderAPI_MakeEdge(gp_Circ(gp_Ax2(at(c[3]), z if c[4] else z.Reversed(), x), math.dist(c[1], c[3])), at(c[1]), at(c[2]))
                if not e.IsDone():
                    raise RuntimeError("edge")
                wire.Add(e.Edge())
                if not wire.IsDone():
                    raise RuntimeError("wire")
            wires.append(wire.Wire())
        f = BRepBuilderAPI_MakeFace(gp_Pln(gp_Ax3(at((0, 0)), z, x)), wires[0], True)
        for w in wires[1:]:
            f.Add(w)
        if not f.IsDone():
            raise RuntimeError("face")
        fix = ShapeFix_Face(f.Face())
        fix.FixOrientation()
        return fix.Face()

    def bezier_block(s):
        w, d = s["size"]
        poles = Array2_gp_Pnt(1, 4, 1, 4)
        for j in range(4):
            for i in range(4):
                poles.SetValue(i + 1, j + 1, gp_Pnt(w * i / 3, d * j / 3, s["heights"][4 * j + i]))
        top = BRepBuilderAPI_MakeFace(Geom_BezierSurface(poles), 1e-9).Face()
        deep = 2 * max(s["heights"])
        below = BRepPrimAPI_MakeBox(gp_Pnt(-w, -d, -2 * deep), gp_Pnt(2 * w, 2 * d, 0)).Shape()
        block = BRepAlgoAPI_Cut(BRepPrimAPI_MakePrism(top, gp_Vec(0, 0, -deep)).Shape(), below).Shape()
        t, p = gp_Trsf(), s["plane"]
        t.SetTransformation(gp_Ax3(gp_Pnt(*p["origin"]), gp_Dir(*p["z"]), gp_Dir(*p["x"])), gp_Ax3())
        return BRepBuilderAPI_Transform(block, t, True).Shape()

    def combine(a, b, boolean):
        m = {"join": BRepAlgoAPI_Fuse, "cut": BRepAlgoAPI_Cut, "intersect": BRepAlgoAPI_Common}[boolean](a, b)
        if not m.IsDone():
            raise RuntimeError("boolean")
        u = ShapeUpgrade_UnifySameDomain(m.Shape())
        u.Build()
        return u.Shape()

    def done(m, what):
        if not m.IsDone():
            raise RuntimeError(what)
        return m.Shape()

    def build(design):
        body = None
        for s in design["steps"]:
            if s["op"] in ("fillet", "chamfer"):
                m = (BRepFilletAPI_MakeFillet if s["op"] == "fillet" else BRepFilletAPI_MakeChamfer)(body)
                all_edges = edges(body)
                for e in all_edges if s["edges"] == "all" else [nearest(all_edges, p, 100) for p in s["edges"]]:
                    if m.Contour(e) == 0:
                        m.Add(s["radius" if s["op"] == "fillet" else "distance"], e)
                m.Build()
                body = done(m, s["op"])
            elif s["op"] == "shell":
                away = List_TopoDS_Shape()
                all_faces = faces(body)
                for p in s["open_faces"]:
                    away.Append(nearest(all_faces, p, 100))
                skin, sharp = BRepOffset_Mode.BRepOffset_Skin, GeomAbs_JoinType.GeomAbs_Intersection
                if s["open_faces"]:
                    m = BRepOffsetAPI_MakeThickSolid()
                    m.MakeThickSolidByJoin(body, away, -s["thickness"], 1e-7, skin, False, False, sharp)
                    body = done(m, "shell")
                else:
                    m = BRepOffsetAPI_MakeOffsetShape()
                    m.PerformByJoin(body, -s["thickness"], 1e-7, skin, False, False, sharp)
                    body = BRepAlgoAPI_Cut(body, done(m, "shell")).Shape()
            else:
                if s["op"] == "bezier_block":
                    tools = [bezier_block(s)]
                elif s["op"] == "extrude":
                    along = gp_Vec(*((s["to"] - s["from"]) * v for v in s["plane"]["z"]))
                    tools = [BRepPrimAPI_MakePrism(face(s["plane"], p, s["from"]), along).Shape() for p in s["profiles"]]
                else:
                    axis = gp_Ax1(gp_Pnt(*s["axis_point"]), gp_Dir(*s["axis_direction"]))
                    tools = [BRepPrimAPI_MakeRevol(face(s["plane"], p, 0), axis).Shape() for p in s["profiles"]]
                if s["boolean"] == "intersect":  # with all profiles together
                    for t in tools[1:]:
                        tools[0] = combine(tools[0], t, "join")
                    tools = tools[:1]
                for t in tools:
                    body = t if body is None else combine(body, t, s["boolean"])
        return body

    def measure(body):
        v, a = GProp_GProps(), GProp_GProps()
        BRepGProp.VolumeProperties_s(body, v, 1e-9)
        BRepGProp.SurfaceProperties_s(body, a, 1e-9)
        return {"volume": v.Mass(), "area": a.Mass(), "valid": BRepCheck_Analyzer(body).IsValid()}

    return build, measure


def worker():
    build, measure = kernel()
    for line in sys.stdin:
        design = json.loads(line)
        try:
            answer = measure(build(design))
        except Exception as e:
            answer = {"error": f"{type(e).__name__}: {e}"[:200]}
        print(json.dumps(answer), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source", nargs="?", help="own, whucad, fusion360 or deepcad; all if left out")
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--seconds", type=float, default=60, help="time limit for each design")
    args = p.parse_args()
    todo, lock, count = queue.Queue(), threading.Lock(), {}
    for d in load(args.source):
        todo.put(d)

    def drive():
        start = lambda: subprocess.Popen([sys.executable, __file__, "--worker"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        proc = start()
        while True:
            try:
                d = todo.get_nowait()
            except queue.Empty:
                proc.stdin.close()
                proc.wait()
                return
            timer = threading.Timer(args.seconds, proc.kill)
            timer.start()
            try:
                proc.stdin.write(json.dumps(d) + "\n")
                proc.stdin.flush()
                answer = json.loads(proc.stdout.readline())
            except (ValueError, OSError):  # it was stopped, or it crashed
                proc.kill()
                proc.wait()
                proc, answer = start(), {"error": "crash or time limit"}
            timer.cancel()
            if "error" in answer:
                answer["verdict"] = "error"
            elif d["volume"] is None:
                answer["verdict"] = "no reference"
            else:
                answer["verdict"] = "same" if abs(answer["volume"] - d["volume"]) <= 1e-6 * abs(d["volume"]) else "different"
            with lock:
                key = d["source"], answer["verdict"]
                count[key] = count.get(key, 0) + 1
                print(json.dumps({"id": d["id"], **answer}), flush=True)

    threads = [threading.Thread(target=drive) for _ in range(args.jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for (source, verdict), n in sorted(count.items()):
        print(f"{source:10} {verdict:13} {n}", file=sys.stderr)


if __name__ == "__main__":
    worker() if sys.argv[1:] == ["--worker"] else main()
