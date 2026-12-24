"""Draws the two figures of the README: pip install cadquery-ocp vtk pillow, then python docs/figures/gallery.py"""
import sys
from pathlib import Path

import vtk
from PIL import Image, ImageChops, ImageDraw, ImageFont
from vtk.util.numpy_support import vtk_to_numpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from build_opencascade import kernel
from cadhistories import load

HISTORY = "whucad/100004102"
SHOWN = [
    "whucad/100003582", "whucad/100002212", "whucad/100003564", "whucad/100004349", "whucad/100003551",
    "fusion360/01001721", "fusion360/01003923", "fusion360/01002675", "fusion360/01009764", "fusion360/01004861",
    "deepcad/0013/00136693", "deepcad/0086/00867729", "deepcad/0055/00551516", "deepcad/0052/00527198", "deepcad/0032/00327567",
]
SIZE, COLUMNS = 400, 5


def meshes(shape):
    """Open CASCADE's triangles, with smooth normals inside each face, and its edges as lines."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.TopAbs import TopAbs_ShapeEnum, TopAbs_Orientation
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS

    BRepMesh_IncrementalMesh(shape, 0.05, False, 0.1)
    faces, lines = vtk.vtkAppendPolyData(), vtk.vtkAppendPolyData()
    walk = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE)
    while walk.More():
        place = TopLoc_Location()
        t = BRep_Tool.Triangulation_s(TopoDS.Face(walk.Current()), place)
        points, cells = vtk.vtkPoints(), vtk.vtkCellArray()
        for i in range(1, t.NbNodes() + 1):
            p = t.Node(i).Transformed(place.Transformation())
            points.InsertNextPoint(p.X(), p.Y(), p.Z())
        for i in range(1, t.NbTriangles() + 1):
            tri = t.Triangle(i)
            ids = [tri.Value(k) - 1 for k in (1, 2, 3)]
            cells.InsertNextCell(3, ids[::-1] if walk.Current().Orientation() == TopAbs_Orientation.TopAbs_REVERSED else ids)
        data = vtk.vtkPolyData()
        data.SetPoints(points)
        data.SetPolys(cells)
        smooth = vtk.vtkPolyDataNormals()
        smooth.SetInputData(data)
        smooth.SplittingOff()
        smooth.ConsistencyOff()
        smooth.Update()
        faces.AddInputData(smooth.GetOutput())
        walk.Next()
    walk = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_EDGE)
    while walk.More():
        edge = TopoDS.Edge(walk.Current())
        if not BRep_Tool.Degenerated_s(edge) and not BRep_Tool.IsClosed_s(edge, face_of(shape, edge)):
            curve = GCPnts_QuasiUniformDeflection(BRepAdaptor_Curve(edge), 0.02)
            points, cells = vtk.vtkPoints(), vtk.vtkCellArray()
            cells.InsertNextCell(curve.NbPoints())
            for i in range(1, curve.NbPoints() + 1):
                p = curve.Value(i)
                cells.InsertCellPoint(points.InsertNextPoint(p.X(), p.Y(), p.Z()))
            data = vtk.vtkPolyData()
            data.SetPoints(points)
            data.SetLines(cells)
            lines.AddInputData(data)
        walk.Next()
    faces.Update()
    lines.Update()
    return faces.GetOutput(), lines.GetOutput()


def face_of(shape, edge):
    """A face that has this edge, to leave out the seams of cylinders, which are no real edges."""
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    f = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE)
    while f.More():
        e = TopExp_Explorer(f.Current(), TopAbs_ShapeEnum.TopAbs_EDGE)
        while e.More():
            if e.Current().IsSame(edge):
                return TopoDS.Face(f.Current())
            e.Next()
        f.Next()


def render(shape, view, up, bounds=None):
    """The shape on white. `bounds` frames it like another one, whose bounds these are. Also returns its own bounds."""
    faces, lines = meshes(shape)
    scene = vtk.vtkRenderer()
    scene.SetBackground(1, 1, 1)
    for data, color, width in ((faces, (0.62, 0.72, 0.84), None), (lines, (0.13, 0.18, 0.25), 2.5)):
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(data)
        mapper.ScalarVisibilityOff()
        if width:
            mapper.SetResolveCoincidentTopologyToPolygonOffset()
            mapper.SetRelativeCoincidentTopologyLineOffsetParameters(0, -4)
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        look = actor.GetProperty()
        look.SetColor(color)
        if width:
            look.SetLineWidth(width * SIZE / 200)
            look.LightingOff()
        else:
            look.SetAmbient(0.35)
            look.SetDiffuse(0.7)
        scene.AddActor(actor)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetMultiSamples(8)
    window.SetSize(3 * SIZE, 3 * SIZE)
    window.AddRenderer(scene)
    camera = scene.GetActiveCamera()
    camera.ParallelProjectionOn()
    camera.SetPosition(*view)
    camera.SetFocalPoint(0, 0, 0)
    camera.SetViewUp(*up)
    own = scene.ComputeVisiblePropBounds()
    scene.ResetCamera(bounds or own)
    window.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(window)
    grab.Update()
    image = grab.GetOutput()
    w, h, _ = image.GetDimensions()
    return Image.fromarray(vtk_to_numpy(image.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3].copy()), own


def inked(image):
    return ImageChops.difference(image, Image.new("RGB", image.size, "white")).getbbox()


def tile(image, box):
    drawn = image.crop(box)
    drawn.thumbnail((SIZE * 0.86, SIZE * 0.86), Image.LANCZOS)
    out = Image.new("RGB", (SIZE, SIZE), "white")
    out.paste(drawn, ((SIZE - drawn.width) // 2, (SIZE - drawn.height) // 2))
    return out


def picture(shape, view=(1, -1.3, 0.9), up=(0, 0, 1)):
    image, _ = render(shape, view, up)
    return tile(image, inked(image))


def history(name, file, view=(1, -1.3, 0.9), up=(0, 0, 1)):
    """The body after every step, all framed like the finished part."""
    build, _ = kernel()
    design = next(d for d in load() if d["id"] == name)
    bodies = [build({"steps": design["steps"][:k + 1]}) for k in range(len(design["steps"]))]
    last, bounds = render(bodies[-1], view, up)
    images = [render(b, view, up, bounds)[0] for b in bodies]
    frames = [inked(i) for i in images]
    box = tuple(f(b[k] for b in frames) for k, f in enumerate((min, min, max, max)))
    label = SIZE // 7
    out = Image.new("RGB", (len(bodies) * SIZE, SIZE + label), "white")
    for i, (image, step) in enumerate(zip(images, design["steps"])):
        out.paste(tile(image, box), (i * SIZE, 0))
        text = f"{i + 1}. {step['op']}" + (f", {step['boolean']}" if i and "boolean" in step else "")
        ImageDraw.Draw(out).text((i * SIZE + SIZE // 2, SIZE + label // 3), text, fill="black", anchor="mm", font=ImageFont.load_default(SIZE // 11))
    out.save(file)


def sheet(ids, file, columns=COLUMNS):
    build, _ = kernel()
    found = {d["id"]: d for d in load() if d["id"] in ids}
    rows = -(-len(ids) // columns)
    out = Image.new("RGB", (columns * SIZE, rows * SIZE), "white")
    for i, name in enumerate(ids):
        out.paste(picture(build(found[name])), (i % columns * SIZE, i // columns * SIZE))
    out.save(file)


if __name__ == "__main__":
    history(HISTORY, Path(__file__).with_name("history.png"))
    sheet(SHOWN, Path(__file__).with_name("gallery.png"))
