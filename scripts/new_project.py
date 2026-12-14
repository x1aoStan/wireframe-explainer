"""Make an independent project. A single argument starts a subject-free studio."""

import argparse
import shutil
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("destination_or_case", metavar="DEST_OR_CASE")
p.add_argument("destination", metavar="DEST", nargs="?")
a = p.parse_args()
if a.destination is None:
    case, name = "studio", a.destination_or_case
else:
    case, name = a.destination_or_case, a.destination
    if case not in ("studio", "ridge", "basin", "radial"):
        p.error("Use DEST alone for a new project, or a known case followed by DEST.")
base = Path(__file__).resolve().parents[1]
dest = Path(name).absolute()
resolved = dest.resolve()
if (
    dest.is_symlink()
    or resolved.exists()
    or resolved == base
    or base in resolved.parents
):
    p.error("Choose a new project folder outside the skill: " + str(dest))
files = [
    f
    for root in ("shared", case)
    for f in (base / "assets" / root).iterdir()
    if f.is_file() and f.suffix in {".py", ".glsl", ".txt"}
]
files.append(base / "scripts" / "review.py")
dest.mkdir(parents=True)
for f in files:
    shutil.copyfile(f, dest / f.name)
print(dest)
print("From the project folder: python render.py check")
if case == "studio":
    print(
        "Edit shot.py and replace the calibration geometry in scene.py before delivery."
    )
