"""Converts the DeepCAD designs again from the authors' files, and compares them with the ones stored here.

    python tools/rebuild_deepcad.py                    # downloads about 200 MB to downloads/
    python tools/rebuild_deepcad.py --archive data.tar # if you have it already

It shows how the designs were made, and changes nothing.
"""
import argparse
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import from_deepcad
import tokens
from cadhistories import load

URL = "http://www.cs.columbia.edu/cg/deepcad/data.tar"


def rounded(steps):
    """The numbers to nine digits, so that the machine's last bit does not matter."""
    return json.loads(json.dumps(steps), parse_float=lambda t: float(f"{float(t):.9g}") + 0.0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--archive", type=Path, help="data.tar, if it is already here")
    archive = p.parse_args().archive or ROOT / "downloads/data.tar"
    if not archive.exists():
        archive.parent.mkdir(exist_ok=True)
        part = archive.with_suffix(".part")
        print("downloading", URL, file=sys.stderr)
        urllib.request.urlretrieve(URL, part)
        part.rename(archive)
    stored = {d["id"].split("/", 1)[1]: d["steps"] for d in load("deepcad")}
    total, different = len(stored), []
    with tarfile.open(archive) as outer, tarfile.open(fileobj=outer.extractfile("data/cad_json.tar.gz"), mode="r|gz") as inner:
        for member in inner:
            name = member.name.removeprefix("cad_json/").removesuffix(".json")
            if name in stored and member.isfile():
                program, *_ = from_deepcad.convert(json.load(inner.extractfile(member)))
                if rounded(tokens.steps(program)) != rounded(stored.pop(name)):
                    different.append(name)
    print(f"{total - len(stored) - len(different)} of {total} designs are the same, {len(different)} differ, {len(stored)} are not in the archive")
    if different or stored:
        sys.exit(f"different: {different[:5]}, missing: {sorted(stored)[:5]}")


if __name__ == "__main__":
    main()
