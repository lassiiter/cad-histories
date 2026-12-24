"""Downloads DeepCAD's data from its authors and converts the designs listed in references/deepcad.jsonl.gz.

    python tools/fetch_deepcad.py                    # about 200 MB, kept in downloads/
    python tools/fetch_deepcad.py --archive data.tar # if you have it already

Writes designs/deepcad/designs.jsonl.gz, in the format of docs/format.md. Each design is compared with the checksum of the
one that the reference volume was found for.
"""
import argparse
import gzip
import hashlib
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import from_deepcad
import tokens

URL = "http://www.cs.columbia.edu/cg/deepcad/data.tar"


def checksum(steps):
    """Of the numbers rounded to nine digits, so that it does not depend on the machine's last bit."""
    rounded = json.loads(json.dumps(steps), parse_float=lambda t: float(f"{float(t):.9g}") + 0.0)
    return hashlib.sha256(json.dumps(rounded, separators=(",", ":")).encode()).hexdigest()[:16]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--archive", type=Path, help="data.tar, if it is already here")
    args = p.parse_args()
    archive = args.archive or ROOT / "downloads/data.tar"
    if not archive.exists():
        archive.parent.mkdir(exist_ok=True)
        part = archive.with_suffix(".part")
        print("downloading", URL, file=sys.stderr)
        urllib.request.urlretrieve(URL, part)
        part.rename(archive)
    with gzip.open(ROOT / "references/deepcad.jsonl.gz", "rt") as lines:
        wanted = {r["id"].split("/", 1)[1]: r for r in map(json.loads, lines)}
    found, changed = {}, []
    with tarfile.open(archive) as outer, tarfile.open(fileobj=outer.extractfile("data/cad_json.tar.gz"), mode="r|gz") as inner:
        for member in inner:
            name = member.name.removeprefix("cad_json/").removesuffix(".json")
            if name in wanted and member.isfile():
                row = dict(wanted[name])
                program, _, scale, _ = from_deepcad.convert(json.load(inner.extractfile(member)))
                steps = tokens.steps(program)
                if checksum(steps) != row.pop("checksum"):
                    changed.append(name)
                found[name] = {"id": row.pop("id"), "source": "deepcad", "license": "unstated, see licenses/README.md",
                               "scale": scale, "steps": steps, **row}
    out = ROOT / "designs/deepcad/designs.jsonl.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8") as f:
        for name in wanted:
            if name in found:
                f.write(json.dumps(found[name], separators=(",", ":")) + "\n")
    print(f"{len(found)} of {len(wanted)} designs written to {out}", file=sys.stderr)
    if changed or len(found) < len(wanted):
        sys.exit(f"missing: {sorted(wanted.keys() - found.keys())[:5]}, not as they were: {changed[:5]}")


if __name__ == "__main__":
    main()
