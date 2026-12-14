"""Calibration only. Replace the geometry and direction for the requested subject."""

import numpy as np
import shot
from drawing import Camera, Layer


def build():
    # A neutral reference plane and three unit axes to check depth and scale.
    guides = Layer()
    x, z = np.meshgrid(np.linspace(-2, 2, 17), np.linspace(-2, 2, 17))
    guides.grid(np.stack((x, 0 * x, z), axis=-1), cells=(8, 8))
    for direction, color in zip(
        np.eye(3), [(1, 0.55, 0.21), (0.56, 0.9, 1), (0.95, 0.91, 0.77)]
    ):
        guides.path([[0, 0, 0], direction], color=color, width=2)
    return {"guides": guides}


def direct(t, layers):
    u = t / shot.SECONDS
    return Camera((3 - u, 2, 4), (0, 0.25, 0), fov=40)


# Optional overlay(t, draw, project, size) draws in screen pixels after rendering.
