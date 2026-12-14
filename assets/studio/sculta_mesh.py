"""Import one strict Sculta OBJ as solid geometry plus selected feature lines."""

from collections import defaultdict
from pathlib import Path
import numpy as np
from drawing import Layer


def load_obj(
    path,
    *,
    scale=1.0,
    z_up=True,
    crease=25.0,
    fill=(0.045, 0.091, 0.15),
    color=(1, 0.8, 0.45),
    width=1.65,
    glow=0.38,
):
    """Return a Layer in original local placement. crease is in degrees."""
    if not 0 <= crease <= 180 or scale <= 0:
        raise ValueError("Check crease and scale")
    vertices, faces = [], []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        tokens = line.partition("#")[0].split()
        if not tokens:
            continue
        if tokens[0] == "v":
            vertices.append([float(x) for x in tokens[1:4]])
        elif tokens[0] == "f":
            indices = [int(t.split("/")[0]) for t in tokens[1:]]
            if any(i == 0 or abs(i) > len(vertices) for i in indices):
                raise ValueError("Invalid OBJ index")
            ids = [i - 1 if i > 0 else len(vertices) + i for i in indices]
            if len(ids) != 3:
                raise ValueError("Expected triangulated Sculta OBJ")
            faces.append(ids)
    if not faces:
        raise ValueError("No faces in OBJ")
    v = np.array(vertices) * scale
    if z_up:
        v = v[:, [0, 2, 1]] * [1, 1, -1]
    f = np.array(faces)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    lengths = np.linalg.norm(n, axis=1)
    if np.any(lengths == 0):
        raise ValueError("Degenerate triangles")
    n /= lengths[:, None]
    layer = Layer()
    layer.triangles(v, f, fill=fill)
    adjacent = defaultdict(list)
    for (a, b, c), normal in zip(f, n):
        for i, j in ((a, b), (b, c), (c, a)):
            adjacent[min(i, j), max(i, j)].append(normal)
    limit = np.cos(np.deg2rad(crease))
    for (i, j), ns in adjacent.items():
        if len(ns) != 2 or ns[0] @ ns[1] < limit - 1e-9:
            layer.path(v[[i, j]], color=color, width=width, glow=glow)
    return layer
