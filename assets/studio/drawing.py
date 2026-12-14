"""World coordinates are right-handed, +Y up. Colors are display RGB, 0..1."""

from dataclasses import dataclass

import numpy as np


def unit(v):
    v = np.asarray(v, dtype=float)
    length = np.linalg.norm(v)
    if length < 1e-10:
        raise ValueError("A direction has zero length. Check eye, target, up or axis.")
    return v / length


def pose(offset=(0, 0, 0), axis=(0, 1, 0), angle=0.0, pivot=(0, 0, 0)):
    """Rotate by radians about a pivot, then translate. Compose with @."""
    x, y, z = unit(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    m = np.eye(4)
    m[:3, :3] += np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)
    m[:3, 3] = np.add(offset, pivot) - m[:3, :3] @ pivot
    return m


@dataclass
class Camera:
    eye: tuple
    target: tuple
    fov: float = 38.0
    up: tuple = (0, 1, 0)
    near: float = 0.05
    far: float = 1000.0

    def matrix(self, width, height):
        n, f = self.near, self.far
        if not (0 < n < f and 0 < self.fov < 179):
            raise ValueError(
                "Check the camera clipping planes and vertical field of view."
            )
        z = unit(np.subtract(self.eye, self.target))
        x = unit(np.cross(self.up, z))
        v = np.eye(4)
        v[:3, :3] = [x, np.cross(z, x), z]
        v[:3, 3] = -v[:3, :3] @ self.eye
        cot = 1 / np.tan(np.deg2rad(self.fov) * 0.5)
        proj = np.array(
            [
                [cot * height / width, 0, 0, 0],
                [0, cot, 0, 0],
                [0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)],
                [0, 0, -1.0, 0],
            ]
        )
        return proj @ v

    def project(self, point, width, height):
        x, y, z, w = self.matrix(width, height) @ np.r_[point, 1.0]
        if w <= 0 or abs(z) > w or abs(x) > w or abs(y) > w:
            return None
        return ((1 + x / w) * width * 0.5, (1 - y / w) * height * 0.5)


class Layer:
    """Upload static local geometry once. Change matrix, gain and visible per frame."""

    def __init__(self):
        self.matrix = np.eye(4)
        self.gain = 1.0
        self.visible = True
        self.solids = []
        self.strokes = []

    def path(
        self, points, color=(1, 0.78, 0.4), width=1.7, glow=0.38, closed=False, at=None
    ):
        """Reveal a line by arc length with at=(start,end), or leave it on."""
        v = np.asarray(points, dtype=float).reshape(-1, 3)
        if len(v) < 2 or width <= 0:
            raise ValueError("A path needs two points or more and positive width.")
        if closed:
            v = np.vstack((v, v[0]))
        distances = np.linalg.norm(np.diff(v, axis=0), axis=1)
        keep = distances > 1e-10
        if not keep.any():
            return
        times = np.full(len(v), -1000.0, dtype=float)
        if at is not None:
            a, b = at
            length = np.r_[0.0, distances.cumsum()]
            times = a + (b - a) * length / length[-1]
        vt = np.column_stack((v, times))
        style = np.broadcast_to([*color, width, glow], (len(v) - 1, 5))
        self.strokes.append(
            np.column_stack((vt[:-1], vt[1:], style))[keep].astype("f4")
        )

    def _surface(self, vertices, uv, indices, fill, wire, width):
        xyz = np.asarray(vertices, dtype=float).reshape(-1, 3)
        style = np.broadcast_to([*fill, *wire, width], (len(xyz), 7))
        data = np.column_stack((xyz, uv, style)).astype("f4")
        self.solids.append(data[np.asarray(indices, dtype=int).reshape(-1)])

    def triangles(self, vertices, indices, fill=(0.057, 0.108, 0.162)):
        """Opaque facets with no internal wires. Add selected edges with path()."""
        self._surface(
            vertices, np.zeros((len(vertices), 2)), indices, fill, (0, 0, 0), 0.0
        )

    def grid(
        self,
        points,
        cells=(12, 12),
        fill=(0.021, 0.054, 0.103),
        wire=(0.42, 0.64, 0.82),
        width=1.18,
        uv=None,
    ):
        """points[rows,cols,3], cells=(column count,row count) independent of samples."""
        pts = np.asarray(points)
        if pts.ndim != 3 or pts.shape[2] != 3 or min(pts.shape[:2]) < 2:
            raise ValueError("Grid needs a rows x columns x 3 array.")
        ny, nx = pts.shape[:2]
        if uv is None:
            u, v = np.meshgrid(
                np.linspace(0, cells[0], nx), np.linspace(0, cells[1], ny)
            )
            uv = np.stack((u, v), axis=-1)
        corner = np.arange(nx * ny).reshape(ny, nx)[:-1, :-1, None]
        idx = corner + np.array([0, 1, nx + 1, 0, nx + 1, nx])
        self._surface(pts, np.asarray(uv).reshape(-1, 2), idx, fill, wire, width)
