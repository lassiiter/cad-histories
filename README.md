# CAD histories

17,784 CAD designs from four sources in one simple format, for anyone who builds or tests a CAD kernel. Each design is a list of steps, such as
"extrude this sketch and cut it from the body" or "fillet these edges", with the volume and area it should have, where independent methods agree.

This is a collection of data. It does not score or rank kernels.

| Source | Designs | Steps used | In this repository |
|---|---|---|---|
| [WHUCAD](https://github.com/fazhihe/WHUCAD) | 2,655 | extrude, revolve, fillet, chamfer, shell | yes, MIT |
| [Fusion 360 Gallery](https://github.com/AutodeskAILab/Fusion360GalleryDataset), through [HistCAD](https://arxiv.org/abs/2602.19171) | 5,204 | extrude | yes, a portion, **for non-commercial research only** |
| [DeepCAD](https://github.com/ChrisWu1997/DeepCAD) | 9,499 | extrude | numbers and reference values only. A script fetches the designs from their authors |
| Our own test parts | 426 | all, and freeform tops | yes, Apache-2.0 |

**The licenses differ. Read [licenses/README.md](licenses/README.md) before you use or pass on any of it.**

## Use

Python 3.9 or newer, nothing to install:

```python
from cadhistories import load, segments

for design in load("whucad"):       # or "own", "fusion360", "deepcad", or nothing for all
    for step in design["steps"]:
        ...                         # call your kernel
    design["volume"], design["area"], design["checked_by"]
```

In other languages, read the files in `designs/` directly: one JSON object on each line, some of them gzipped. The [format](docs/format.md) fits on one page.

To add the DeepCAD designs, which downloads about 200 MB:

```
python tools/fetch_deepcad.py
```

[`tools/build_opencascade.py`](tools/build_opencascade.py) is a complete example that builds every kind of step in Open CASCADE and compares the results.
[`docs/references.md`](docs/references.md) says how the reference values were found and what they do not cover.

## What was left out

Designs with splines, ellipses, tapers, drafts, mirrors, holes made by a hole tool or partial turns, and sketches whose loops cross or touch in the Fusion and WHUCAD parts.
The WHUCAD designs come from its hand-built part only.

## Credit

Please cite the sources that you use:

- R. Fan, F. He, Y. Liu, Y. Song, L. Fan and X. Yan. A parametric and feature-based CAD dataset to support human-computer interaction for advanced 3D shape learning. *Integrated Computer-Aided Engineering* 32(1), 2025.
- K. D. D. Willis et al. [Fusion 360 Gallery: A Dataset and Environment for Programmatic CAD Construction from Human Design Sequences](https://arxiv.org/abs/2010.02392). *ACM Transactions on Graphics* 40(4), 2021.
- X. Dong et al. [HistCAD: Constraint-Aware Parametric CAD Histories for Evaluating Editability](https://arxiv.org/abs/2602.19171). arXiv:2602.19171.
- R. Wu, C. Xiao and C. Zheng. [DeepCAD: A Deep Generative Network for Computer-Aided Design Models](https://arxiv.org/abs/2105.09492). *ICCV*, 2021.
