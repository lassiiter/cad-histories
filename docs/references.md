# Where the reference values come from

A design has a `volume` only if at least two independent ways to get it agree to one part in a million. `checked_by` names them:

| Name | What it is |
|---|---|
| `formula` | A formula or a two-dimensional integral, for some of our own parts |
| `sections` | [`tools/sections.py`](../tools/sections.py) integrates the drawing. It uses no CAD kernel and covers designs whose extrusions all run along one direction |
| `Open CASCADE` | Version 8.0.1 |
| `NVIDIA usd-brep` | Version 2.0.0, which was not run on every design |
| `solidgrad` | [solidgrad](https://github.com/lassiiter/solidgrad), several versions of December 2026. The makers of this data set also make solidgrad |

If you test one of these kernels, or want nothing that rests on solidgrad, choose by this field:

```python
fair = [d for d in load() if len(set(d["checked_by"]) - {"solidgrad"}) >= 2]
```

| | Own | WHUCAD | Fusion 360 | DeepCAD |
|---|---|---|---|---|
| Designs | 426 | 2,655 | 5,204 | 9,499 |
| with a volume | 409 | 2,340 | 5,173 | 9,289 |
| of these, found without any kernel | 234 | 469 | 4,115 | 7,387 |
| of these, confirmed twice without solidgrad | 331 | 844 | 4,458 | 8,000 |
| with an area | 353 | 2,333 | 5,125 | 8,354 |

`area` is given where two kernels that agree on the volume also agree on the area to one part in a million. Nothing without a kernel checks it.

Limits:

- A missing value does not mean that the design is wrong. Often only one kernel could build it, or the design leaves open what is meant.
- Volume does not see everything. A result can have the right volume and still have a thin gap or a wrong face.
- Where a source stores rounded numbers, the reference is for the design as stored here, not as its author meant it.
- DeepCAD does not say which way a half circle bends, and 14 designs here have an outline that crosses itself because of it. They carry a `note`.
