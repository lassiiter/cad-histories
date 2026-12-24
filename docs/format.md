# Format

Each line of a `designs/*/*.jsonl` or `.jsonl.gz` file is one design, as a JSON object. `cadhistories.problems(design)` checks one against this page.

| Field | Meaning |
|---|---|
| `id` | `source/name`, unique |
| `source`, `license` | Where it comes from and its terms, see [licenses](../licenses/README.md) |
| `name` | A description, for our own parts |
| `scale` | The size here divided by the size in the source file, where known |
| `steps` | The construction, in order |
| `volume`, `area` | Reference values, or `null` where nothing independent confirms them |
| `checked_by` | What agrees on `volume` to one part in a million, see [references](references.md) |

Designs from other data sets are scaled so that the part's box has a diagonal of about 100. Our own parts keep their size, some tens of units.
Numbers are stored as they come from the source, so faces meant to touch can be a hundred-thousandth apart. That is part of the test.

## Steps

The first step makes the body. Every later one changes it. There is always one body, though it may have several separate lumps.

`extrude`, `revolve` and `bezier_block` make a tool and combine it with the body by `boolean`: `join`, `cut` or `intersect`.
Their `plane` has an `origin` and the unit vectors `x`, `y` and `z`, right-handed.

| `op` | Fields |
|---|---|
| `extrude` | `profiles`, swept along `z` from height `from` to height `to` |
| `revolve` | `profiles`, turned a full circle about the line through `axis_point` along `axis_direction` |
| `bezier_block` | The block over the rectangle 0 to `size` in the plane, from height 0 up to a bicubic Bézier surface. `heights` has its 16 control heights, `x` fastest, evenly spaced |
| `fillet` | `radius`, `edges` |
| `chamfer` | `distance`, `edges`. The distance is measured along both faces |
| `shell` | `thickness`, `open_faces`. The walls grow inwards. An empty list leaves a closed cavity |

`edges` is `"all"` or a list of points. Each point lies on the edge meant, in the body as it is before that step.
Edges that run on tangentially are included. `open_faces` is a list of points, each on a face to remove.

## Profiles

A step has one or more profiles. They are combined with the body one after the other, except that `intersect` uses all of them together.
A profile is a list of loops: the outer one first, then its holes. A loop is a list of curves in the plane's `x` and `y`:

| Curve | Meaning |
|---|---|
| `["line", x, y]` | From this point to where the next curve starts |
| `["arc", x, y, cx, cy, ccw]` | The same along a circle about `(cx, cy)`, counterclockwise if `ccw` is true |
| `["circle", cx, cy, r]` | A whole circle, alone in its loop |

The last curve ends where the first starts. `cadhistories.segments(loop)` gives each curve with both its ends. Loops can run either way round.

## Example

A plate with a hole and one rounded edge:

```json
{"id": "own/example", "source": "own", "license": "Apache-2.0", "steps": [
  {"op": "extrude", "boolean": "join", "plane": {"origin": [0, 0, 0], "x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]},
   "from": 0, "to": 8, "profiles": [[
     [["line", 0, 0], ["line", 40, 0], ["line", 40, 30], ["line", 0, 30]],
     [["circle", 15, 12, 3]]]]},
  {"op": "fillet", "radius": 2, "edges": [[40, 0, 4]]}],
 "volume": null, "area": null, "checked_by": []}
```
