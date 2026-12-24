<div align="center">

# CAD Histories: Parametric Designs with Independent Reference Values

[Tristan Lassiter](https://github.com/lassiiter)

![Designs](https://img.shields.io/badge/designs-17%2C784-blue.svg)
[![License](https://img.shields.io/badge/license-differs%20by%20source-orange.svg)](licenses/README.md)
![Python](https://img.shields.io/badge/python-%E2%89%A53.9-blue.svg)

[Format](docs/format.md) · [Reference values](docs/references.md) · [Licenses](licenses/README.md) · [Citation](#citation)

![A joystick after each of its eight steps, from a block to the finished part](docs/figures/history.png)

</div>

**Figure 1.** A design is stored as the steps that build it. This one, from WHUCAD, has eight ([source](docs/figures/gallery.py)).

## Abstract

> A geometry kernel is best tested on parts that people really designed, but public CAD datasets each have their own format and
> conventions, and few say what the correct result is. CAD Histories brings 17,784 designs from DeepCAD, the Fusion 360 Gallery, WHUCAD
> and our own test parts into one format that belongs to no kernel. Each design is a short list of extrusions, revolves, Booleans,
> fillets, chamfers and shells. For 17,211 of them a reference volume is given, on which at least two independent methods agree to
> one part in a million. For 12,205 of these, one of the methods uses no CAD kernel at all.

## Why it is useful

- **One reader instead of four.** The sources differ in units, sketch planes, arc directions and how holes are marked. Here these are settled once and written down.
- **A known answer.** A kernel can return a wrong solid without an error. A reference volume and area make that visible, and each value lists what confirmed it.
- **Real difficulties.** The numbers are kept as the sources store them, so faces that should touch can miss each other by a hundred-thousandth, as they do in practice.
- **More than extrusions.** WHUCAD and our own parts add the revolves, fillets, chamfers and shells that DeepCAD and the Fusion sequences lack.
- **Self-contained.** Designs, references and reader are in one small repository, and need no download or CAD software.

It can be used to test a kernel for correctness and regressions, to compare speed on the same work, or as input for research on
CAD programs. It contains no scores and does not rank kernels.

## Contents

**Table 1.** The designs, by source. Steps and curves are medians, with the largest in brackets.

| Source | Designs | Steps | Sketch curves | Operations |
| --- | ---: | ---: | ---: | --- |
| [DeepCAD](https://github.com/ChrisWu1997/DeepCAD) [1] | 9,499 | 2 (39) | 16 (11,393) | Extrude |
| [Fusion 360 Gallery](https://github.com/AutodeskAILab/Fusion360GalleryDataset) [2, 3] | 5,204 | 2 (38) | 7 (426) | Extrude |
| [WHUCAD](https://github.com/fazhihe/WHUCAD) [4] | 2,655 | 3 (13) | 9 (436) | Extrude, revolve, fillet, chamfer, shell |
| Our own parts | 426 | 3 (7) | 4 (16) | The same, and freeform tops |

<p align="center">
  <img src="docs/figures/gallery.png" width="880" alt="Fourteen mechanical parts and a house, five from each of three sources">
</p>

**Figure 2.** Designs from WHUCAD (top), the Fusion 360 Gallery (middle) and DeepCAD (bottom).

About half of the DeepCAD designs were drawn at random, and the rest from those with at least four profiles and an arc or circle.
The set is therefore harder than DeepCAD as a whole.

## Reference values

**Table 2.** Designs with a reference, and how it was confirmed.

| | DeepCAD | Fusion 360 | WHUCAD | Own |
| --- | ---: | ---: | ---: | ---: |
| With a volume | 9,289 | 5,173 | 2,340 | 409 |
| of these, confirmed without a CAD kernel | 7,387 | 4,115 | 469 | 234 |
| With an area | 8,354 | 5,125 | 2,333 | 353 |

Where all extrusions of a design share one direction, the part is a stack of slabs with constant sections $A_k$ and heights $h_k$, so

```math
V = \sum_k h_k A_k, \qquad A_k = \int \ell_k(x) \, dx,
```

where $\ell_k(x)$ is the length that a vertical line at $x$ has inside the section. It is smooth between the ends, crossings and turning
points of the sketch curves, and [`tools/sections.py`](tools/sections.py) integrates it piece by piece with Gauss quadrature. The
other methods are formulas, Open CASCADE, NVIDIA usd-brep and [SolidGrad](https://github.com/lassiiter/solidgrad), which is by the same author.
[Reference values](docs/references.md) shows how to choose by method, for example to leave SolidGrad out.

## Quick start

There is nothing to install. From a clone of this repository:

```python
from cadhistories import load

for design in load("whucad"):            # or "deepcad", "fusion360", "own", or nothing for all
    for step in design["steps"]:
        print(step["op"], step.get("boolean"))   # call your kernel here
    print(design["volume"], design["area"], design["checked_by"])
```

In other languages, read `designs/` directly: one JSON object on each line, gzipped except for our own parts. The [format](docs/format.md) fits on one page.
[`tools/build_opencascade.py`](tools/build_opencascade.py) is a complete example that builds every kind of step and compares the results:

```bash
pip install cadquery-ocp
python tools/build_opencascade.py whucad --jobs 4 > answers.jsonl
```

## Limitations

- **Coverage.** Designs with splines, ellipses, tapers, drafts, mirrors or partial turns were left out, and so were Fusion and WHUCAD sketches whose loops cross or touch.
- **Volume is not everything.** A solid can have the right volume and still have a thin gap or a wrong face. Areas are confirmed by kernels only.
- **Selection.** 573 designs have no reference, often because only one kernel could build them. Judging only by the others favors designs that kernels already handle.
- **Intent.** New bodies are united with the rest, and sizes are scaled. The result is the design as stored here, which may differ from what its author saw.
- **Faulty sources.** 14 DeepCAD designs have an outline that crosses itself, because a half circle is stored the wrong way round. They carry a note.

## License

**Each source has its own terms**, given in every design's `license` field and explained in [licenses](licenses/README.md).

| Part | Terms |
| --- | --- |
| Code, documentation and our own parts | [Apache-2.0](LICENSE) |
| WHUCAD | [MIT](licenses/whucad-mit.txt) |
| Fusion 360 Gallery | [Autodesk's license](licenses/fusion360-gallery.md): **non-commercial research only**. This is a modified portion, not the dataset itself |
| DeepCAD | Its authors state none. The designs come from public Onshape documents, see [what is known](licenses/README.md#deepcad) |

## Citation

Please cite the sources that you use, listed below, and this collection:

```bibtex
@misc{lassiter2026cadhistories,
  author = {Lassiter, Tristan},
  title  = {{CAD} Histories: Parametric Designs with Independent Reference Values},
  year   = {2026},
  url    = {https://github.com/lassiiter/cad-histories}
}
```

## References

1. R. Wu, C. Xiao and C. Zheng. [DeepCAD: A Deep Generative Network for Computer-Aided Design Models](https://arxiv.org/abs/2105.09492). *ICCV*, 2021.
2. K. D. D. Willis et al. [Fusion 360 Gallery: A Dataset and Environment for Programmatic CAD Construction from Human Design Sequences](https://arxiv.org/abs/2010.02392). *ACM Transactions on Graphics*, 2021.
3. X. Dong et al. [HistCAD: Constraint-Aware Parametric CAD Histories for Evaluating Editability](https://arxiv.org/abs/2602.19171). arXiv:2602.19171. Source of the Fusion 360 design histories used here.
4. R. Fan et al. [A parametric and feature-based CAD dataset to support human-computer interaction for advanced 3D shape learning](https://doi.org/10.3233/ICA-240744). *Integrated Computer-Aided Engineering*, 2025.
