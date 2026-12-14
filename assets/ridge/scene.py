import numpy as np
from math import *

faces = []
edges = []


def line(a, b, w=1, l=1):
    edges.append((*a, *b, w, l))


def path(p, w=1, l=1, loop=False):
    for a, b in zip(p, p[1:] + p[: int(loop)]):
        line(a, b, w, l)


def quad(a, b, c, d, col):
    faces.extend([(*v, *col) for v in (a, b, c, c, d, a)])


def ring(x, y, z, w, b):
    return [
        (x + i * w * 0.5, y, z + j * b * 0.5)
        for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]


def box(x, y, z, w, h, b, c=(24, 15, 10), e=0.65, L=0.65, top=True):
    a = ring(x, y, z, w, b)
    r = ring(x, y + h, z, w, b)
    for i in range(4):
        quad(
            a[i - 1],
            a[i],
            r[i],
            r[i - 1],
            tuple(t * (1 if i == 3 else 0.62) for t in c),
        )
        if e:
            line(a[i], r[i], e, L)
    quad(*r, tuple(t * 1.31 for t in c))
    if e and top:
        path(r, e, L, True)


def roof(x, y, z, w, d, h, ridge, style=1):
    def pt(i, t, a):
        u, v = [(t, 1), (1, -t), (-t, -1), (-1, t)][i]
        f = abs(u * v) ** 3.6
        return (
            x + (u * (1 - a) * w + u * ridge * a) / 2,
            y
            + h
            * (
                0.31 * a
                + 0.69 * a * a
                + 0.17 * f * (1 - a) ** 3
                + 0.04 * abs(u) ** 5 * a
            ),
            z + v * (1 - a) * d / 2,
        )

    for i in range(4):
        for j in range(24):
            t = j / 12 - 1
            f = t + 1 / 12
            for m in range(8):
                a = m / 8
                b = a + 1 / 8
                A = pt(i, t, a)
                B = pt(i, t, b)
                quad(
                    A,
                    B,
                    pt(i, f, b),
                    pt(i, f, a),
                    (32, 22, 11) if i % 2 == 0 else (20, 13, 9),
                )
                if j == 0:
                    line(A, B, 1.32 * style, 1.25)
                elif not j % 2:
                    line(A, B, 0.46 * style, 0.15)
            p, q = pt(i, t, 0), pt(i, f, 0)
            line(p, q, 1.43 * style, 1.18)
            p1, q1 = [(u, v - 1.6 * style, r) for u, v, r in (p, q)]
            quad(p, q, q1, p1, (56, 32, 12))
            line(p1, q1, 0.53 * style, 0.72)
            if ridge and i == 0:
                line(pt(i, t, 1), pt(i, f, 1), 1.6, 1.12)
        xx, yy, zz = pt(i, -1, 0)
        line(
            (xx, yy, zz),
            (xx + (xx - x) * 0.035, yy + 2.4 * style, zz + (zz - z) * 0.035),
            0.92,
            1.18,
        )
    if not ridge:
        box(x, y + h, z, 1.4, 4, 1.4, (88, 61, 20), 0.86, 1.4)
        line((x, y + h, z), (x, y + h + 7, z), 1, 1.65)
    else:
        for k in [-1, 1]:
            X = x + k * ridge / 2
            line((X, y + h * 1.06, z), (X + k * 1.1, y + h * 1.06 + 2.5, z), 0.94, 1.3)


def hall(x, y, z, s, main=False):
    w = 84 * s
    d = 69 * s
    box(x, y, z, 108 * s, 3 * s, 86 * s, (29, 19, 12), 0.94, 0.92)
    box(x, y + 3 * s, z, 96 * s, 3 * s, 79 * s, (33, 21, 14), 0.7, 0.83)
    for i in range(4):
        box(
            x,
            y + i * 1.45 * s,
            z + (54 - i * 2.4) * s,
            29 * s,
            1.45 * s,
            2.5 * s,
            (46, 33, 16),
            0.63,
            0.76,
        )
    y += 6 * s
    box(x, y, z, w, 40 * s, d, (28, 14, 9), 1, 1)
    for k in (-1, 1):
        for j in (-1.5, -0.5, 0.5, 1.5):
            box(
                x + j * 26 * s,
                y,
                z + k * 35 * s,
                3.3 * s,
                40 * s,
                3 * s,
                (83, 48, 18),
                0.88,
                1.35,
            )
        for m in (-1, 0, 1):
            xx = x + 26 * m * s
            box(xx, y, z + k * 35 * s, 14 * s, 27 * s, 1 * s, (8, 6, 5), 0.92, 1)
            line(
                (xx, y, z + k * 35.7 * s),
                (xx, y + 27 * s, z + k * 35.7 * s),
                0.51,
                0.52,
            )
        for m in (-1, 0, 1):
            box(
                x + k * 42 * s,
                y + s * 21,
                z + m * 17 * s,
                0.4,
                13 * s,
                11 * s,
                (11, 7, 5),
                0.52,
                0.38,
            )
    for j in (35, 39):
        box(x, y + j * s, z, 91 * s, 2 * s, 76 * s, (45, 27, 10), 0.85, 0.92)
    roof(x, y + 42 * s, z, 131 * s, 106 * s, (13 if main else 27) * s, 62 * s, s**0.35)
    if main:
        box(x, y + 49 * s, z, 63 * s, 28 * s, 54 * s, (25, 16, 9), 0.92, 0.89)
        for j in range(-2, 3):
            box(
                x + 12 * j * s,
                y + 53 * s,
                z + 27 * s,
                8 * s,
                17 * s,
                1,
                (12, 9, 6),
                0.62,
                0.54,
            )
        box(x, y + 74 * s, z, 68 * s, 3 * s, 58 * s, (52, 29, 9), 0.87, 0.97)
        roof(x, y + 77 * s, z, 99 * s, 84 * s, 25 * s, 54 * s)


def pagoda(x, y, z, s, base=False):
    if base:
        box(x, y, z, 39 * s, 23 * s, 38 * s, (39, 19, 10), 1, 0.9)
        box(x, y, z + 19 * s, 13 * s, 15 * s, 1, (9, 6, 3), 0.83, 0.92)
        roof(x, y + 23 * s, z, 53 * s, 51 * s, 9 * s, 0, 0.72)
        y += 32 * s
    box(x, y, z, 42 * s, 2 * s, 42 * s)
    for i in (-1, 1):
        for j in (-1, 1):
            box(
                x + i * 16 * s,
                y,
                z + j * 16 * s,
                2.4 * s,
                25 * s,
                2.4 * s,
                (69, 40, 16),
                0.9,
                1.19,
            )
    box(x, y + 24 * s, z, 37 * s, 2 * s, 37 * s)
    roof(x, y + 26 * s, z, 59 * s, 59 * s, 21 * s, 0, 0.88)


def terrace(x, y, z, w, d):
    box(x, y - 106, z, w, 105, d, (17, 10, 9), 0.72, 0.68)
    box(x, y - 2, z, w + 1, 2, d + 1, (27, 18, 12), 1, 0.98)
    for a, b in zip(
        ring(x, y, z, w - 3, d - 3),
        ring(x, y, z, w - 3, d - 3)[1:] + ring(x, y, z, w - 3, d - 3)[:1],
    ):
        n = round(dist(a, b) / 13)
        for j in range(n):
            u, _, v = [i + (k - i) * j / n for i, k in zip(a, b)]
            if abs(v - z) < 18 and u < x - w * 0.4:
                continue
            box(u, y, v, 1.85, 3.6, 1.85, (82, 55, 29), 0.55, 0.88)


def stairs(x, y, z, x2, y2, n, w):
    dx = (x - x2) / n
    dy = (y - y2) / n
    for j in range(n):
        u = x - j * dx
        h = y - j * dy
        box(u - dx / 2, h - 24, z, dx + 0.03, 24, w, (64, 43, 21), 0)
        line((u - dx, h, z - w / 2), (u - dx, h, z + w / 2), 0.78, 0.83)
        if not j % 3:
            for k in (-1, 1):
                box(u, h, z + k * w / 2, 1.35, 5.5, 1.35, (86, 58, 25), 0.51, 0.77)
    for k in [-1, 1]:
        for dy1 in (1, 5):
            line((x, y + dy1, z + k * w / 2), (x2, y2 + dy1, z + k * w / 2), 0.75, 0.84)


terrace(0, 0, 0, 161, 137)
hall(0, 0, 0, 0.964, True)
terrace(-241, -63, 35, 152, 133)
hall(-261, -63, 40, 0.64)
box(-208, -63, -17, 46, 26, 45)
pagoda(-210, -63, 75, 0.82, True)
pagoda(-208, -37, -17, 1.04)
terrace(-418, -134, 82, 113, 92)
hall(-414, -134, 80, 0.55)
stairs(-80, 0, 0, -151, -63, 31, 27)
box(-158, -70, 0, 16, 7, 28)
stairs(-317, -63, 45, -371, -134, 33, 25)


# Terrain follows a meandering ridge with a saddle and two steep shoulders.
def surface(x, z):
    r = z + 0.184 * x
    lerp = np.interp
    crown = lerp(
        x,
        [
            -1550,
            -890,
            -652,
            -552,
            -475,
            -397,
            -350,
            -306,
            -220,
            -162,
            -100,
            -76,
            0,
            89,
            143,
            260,
            750,
        ],
        [
            -666,
            -300,
            -217,
            -165,
            -147,
            -126,
            -114,
            -90,
            -66,
            -53,
            -37,
            -24,
            -17,
            -14,
            -32,
            -132,
            -710,
        ],
    )
    v = abs(r)
    back = r < 0
    bank = lerp(
        v, [0, 60, 102, 141, 215, 345, 500, 1000], [0, 3, 9, 25, 68, 205, 390, 1100]
    )
    wav = (
        sin(x * 0.012 + r * 0.019) * 15
        + cos(x * 0.022 + r * 0.013) * 10
        + sin(0.036 * x - 0.014 * r) * 4
        + cos(0.035 * r + 0.008 * x) * 4
        + 1.1 * sin(x * 0.054 + r * 0.048)
    )
    cut = sin(0.015 * x + 0.004 * r) * 0.14
    return (
        crown
        - bank * (1 + cut * 0.24 + (-0.68 if back else 0))
        + wav * min(0.49, 0.07 + v / 350)
        + 6 * exp(-(((x + 35) / 110) ** 2) - ((r - 110) / 60) ** 2)
    )


from functools import cache


@cache
def grid(i, j):
    a = -0.30
    x = 35 * (i * cos(a) + j * sin(a))
    z = 35 * (j * cos(a) - i * sin(a))
    return (x, surface(x, z), z, i, j)


mesh = []
for i in np.arange(-31, 14, 0.25):
    for j in np.arange(-18, 18, 0.25):
        a = grid(i, j)
        b = grid(i + 0.25, j)
        c = grid(i + 0.25, j + 0.25)
        d = grid(i, j + 0.25)
        mesh.extend((a, b, c, c, d, a))
