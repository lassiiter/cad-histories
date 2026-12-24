# Licenses, by source

There is no single license for this repository. Every design has a `license` field, and each source has its own folder.

| Folder | License | What it asks of you |
|---|---|---|
| code, docs and `designs/own` | [Apache-2.0](../LICENSE) | Keep the notices |
| `designs/whucad` | [MIT](whucad-mit.txt), © 2025 Rubin Fan | Keep the copyright notice |
| `designs/fusion360` | [Fusion 360 Gallery Dataset License](fusion360-gallery.md) | **Non-commercial research only**, see below |
| `designs/deepcad` | None stated by its authors, see below | Decide for yourself |

## Fusion 360 Gallery

`designs/fusion360` is a modified portion of the Fusion 360 Gallery Dataset by Autodesk, Inc. It is not the dataset itself, which
is at https://github.com/AutodeskAILab/Fusion360GalleryDataset. By using this folder you accept Autodesk's license, and in particular:

- You may use, copy, change and pass on these designs only for non-commercial research (items 1 and 3).
- Whoever you pass them to must be bound by terms at least as strict, including Autodesk's disclaimer and indemnity (items 7 and 8), and this notice must stay with them.
- You may not try to link a design to the person who made it (item 4).

What was changed: the sketches and extrusions were read from [HistCAD](https://arxiv.org/abs/2602.19171), which rounds them to four decimals
and adds constraints. Here the constraints are left out, new bodies are united, and each part is scaled to a box diagonal of 100.
The `id` is HistCAD's, not Autodesk's. [HistCAD](https://huggingface.co/datasets/DongXintong/HistCAD) itself is marked MIT, without saying more about
the designs it took from Autodesk. Autodesk's terms are the stricter ones, so they are followed here.

The middle row of `docs/figures/gallery.png` shows five of these designs, so the same terms apply to that picture.

If you need designs for commercial work, delete this folder. Nothing else depends on it.

## WHUCAD

The designs come from the part of WHUCAD that its authors built by hand after models of the ABC dataset (folders 0100 to 0103).
They were converted to the format used here and scaled. Source: https://github.com/fazhihe/WHUCAD.

## DeepCAD

`designs/deepcad` was converted from the construction sequences published with [DeepCAD](https://github.com/ChrisWu1997/DeepCAD). DeepCAD's code is
MIT, but its authors state no license for the designs. What is known about them:

- They were read from public Onshape documents that the [ABC dataset](https://deep-geometry.github.io/abc-dataset), released in April 2019, links to.
  ABC says that the copyright belongs to each model's creator, and refers to Onshape's terms of use for the license.
- Those [terms](https://www.onshape.com/en/legal/terms-of-use), section 1(g), give anyone a worldwide, royalty-free license to use, copy, modify,
  publish, distribute and sublicense public documents without restriction, if the document was made before 7 August 2018 and has no
  LICENSE tab, or was made later by a user of the free plan.
- Not covered are documents with a LICENSE tab that says otherwise, and later ones of paying users. DeepCAD's files do not say which
  designs these are, if any.
- [HistCAD](https://huggingface.co/datasets/DongXintong/HistCAD) publishes 153,534 designs derived from DeepCAD, marked MIT.

If you made one of these designs and want it removed, please open an issue.
