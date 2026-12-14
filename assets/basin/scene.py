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


# x,z = rear tower; rotation describes the building axis in the horizontal plane
sites = [
    ("长陵", 0, -167, 0, 1, 0, 0, -58),
    ("献陵", -595, -630, -0.20, 0.50, 4.31, 17, -61),
    ("景陵", 792, 55, -0.66, 0.63, 4.48, 17, -63),
    ("裕陵", -1025, -1670, -0.15, 0.55, 4.72, 8, -70),
    ("茂陵", -1650, -1710, -0.16, 0.53, 4.98, -20, -51),
    ("泰陵", -2590, -2690, 0.08, 0.53, 5.26, -8, -55),
    ("康陵", -3930, -2400, 1.23, 0.54, 5.55, -16, -66),
    ("庆陵", -952, -1020, -0.2, 0.72, 5.86, -69, 7),
    ("定陵", -2830, 220, 1.21, 0.94, 6.14, 4, -65),
    ("昭陵", -3480, 631, 0.85, 0.65, 6.41, -7, -49),
    ("永陵", 910, 1080, -0.68, 0.86, 6.75, -6, -30),
    ("德陵", 1840, 1180, -1.33, 0.57, 6.94, 13, -57),
    ("思陵", -5880, 2950, -0.27, 0.42, 7.12, 0, -65),
]


def temple(x, z, w, deep, h, level=0, upper=0):
    q = w / 84
    box(x, level, z, w * 1.18, 2.1 * q, deep * 1.3, (63, 38, 21), 1.05, 0.84)
    box(x, level + 2.1 * q, z, w * 1.1, 2 * q, deep * 1.2, (88, 55, 25), 0.94, 1.03)
    for i in [-1, 0, 1]:
        for j in range(4):
            box(
                x + i * w * 0.31,
                level + j * q,
                z + deep * 0.6 + (3.5 - j) * q,
                w * 0.13,
                q,
                1.3 * q,
                (84, 57, 31),
                0.53,
                0.69,
            )
    y = level + 4.1 * q
    box(x, y, z, w, h, deep, (48, 22, 11), 1, 1)
    for side in [-1, 1]:
        for i in range(-4, 5):
            xx = x + i * w / 9
            box(
                xx,
                y,
                z + side * 0.51 * deep,
                w * 0.079,
                h * 0.81,
                0.4,
                (11, 6, 3),
                0.55,
                0.63,
            )
        for i in range(10):
            xx = x + (i - 4.5) * w / 9
            box(
                xx,
                y,
                z + side * 0.544 * deep,
                w * 0.016,
                h,
                1.1,
                (110, 56, 18),
                0.68,
                0.89,
            )
    box(x, y + h, z, w * 1.1, q * 1.6, deep * 1.18, (80, 49, 14), 1, 1)
    if upper:
        roof(x, y + h + q, z, w * 1.25, deep * 1.47, 7 * q, w * 0.65, q**0.42)
        box(x, y + h + 7 * q, z, w * 0.89, 5 * q, deep * 0.82, (53, 24, 14), 0.71, 0.97)
        y += 11.6 * q
    roof(x, y + h + q, z, w * 1.18, deep * 1.38, 12 * q, w * 0.74, q**0.4)


def precinct():
    # Three courtyards, main hall, gatehouses and soul tower
    box(0, -0.4, 175, 164, 1, 385, (19, 12, 7), 1.55, 1)
    for k in [-1, 1]:
        box(k * 81, 0, 175, 2.2, 5, 386, (61, 32, 17), 1, 1.12)
        for z in range(-16, 370, 9):
            line((k * 82.5, 0, z), (k * 82.5, 5, z), 0.7, 0.78)
        box(k * 49, 0, 366, 64, 5, 2, (63, 36, 18), 1, 1.05)
    for z in [85, 283]:
        for k in [-1, 1]:
            box(k * 49, 0, z, 65, 5, 2, (57, 34, 16), 0.92, 0.95)
    for zz, d in [(56, 57), (241, 95), (325, 78)]:
        box(0, 0.62, zz, 12, 0.12, d, (40, 26, 14), 0.55, 0.48)
    temple(0, 172, 77, 36, 10, upper=1)
    temple(0, 283, 41, 17, 8)
    temple(0, 366, 35, 13, 7)
    temple(0, 85, 23, 10, 6)
    for k in [-1, 1]:
        temple(60 * k, 336, 16, 13, 7, upper=1)
        temple(69 * k, 204, 13, 41, 5)
    box(0, 0, 0, 39, 15, 37, (55, 29, 14), 1, 1)
    box(0, 15, 0, 43, 2, 41, (70, 43, 23), 1, 1.12)
    temple(0, 0, 26, 20, 10, 17, 1)
    for i in range(13):
        a = pi * i / 12
        b = a + pi / 12
        if i < 12:
            line(
                (4 * cos(a), 6 + 4 * sin(a), 18.6),
                (4 * cos(b), 6 + 4 * sin(b), 18.6),
                0.8,
                1,
            )
    for k in [-1, 1]:
        line((4 * k, 6, 18.6), (4 * k, 0, 18.6), 0.85, 1)

    # burial mound and circular enclosure
    def pt(a, r, h):
        return (cos(a) * r, h, -161 + sin(a) * r)

    for j in range(18):
        r = 161 * cos(j * pi / 36)
        r2 = 161 * cos((j + 1) * pi / 36)
        h = 5 + 51 * sin(j * pi / 36)
        h2 = 5 + 51 * sin((j + 1) * pi / 36)
        for i in range(96):
            a = i * pi / 48
            b = a + pi / 48
            quad(
                pt(a, r, h),
                pt(b, r, h),
                pt(b, r2, h2),
                pt(a, r2, h2),
                (18 + j * 0.42, 12 + j * 0.23, 7),
            )
            if j in [0, 4, 7, 10, 13, 16]:
                line(
                    pt(a, r, h + 0.24),
                    pt(b, r, h + 0.24),
                    0.88 if j else 1.29,
                    0.53 if j else 0.68,
                )
            if not j:
                quad(pt(a, r, h), pt(b, r, h), pt(b, r, -1), pt(a, r, -1), (44, 25, 11))
                line(pt(a, r, 0), pt(b, r, 0), 0.72, 0.65)


precinct()
base = np.float32(faces)
segments = np.float32(edges)


def place(p, site, n):
    name, x, z, rot, s, delay, _, _ = site
    a = p.copy()
    u = p[:, 0] * s
    v = p[:, 2] * s
    if n and n not in [7, 8, 10]:
        v *= 0.76
    a[:, 0] = x + u * cos(rot) + v * sin(rot)
    a[:, 2] = z + v * cos(rot) - u * sin(rot)
    a[:, 1] *= s
    a[:, 1] += 0.9
    return a


fs = []
ls = []
for n, site in enumerate(sites):
    f = place(base, site, n)
    e = segments.copy()
    for j in (0, 3):
        e[:, j : j + 3] = place(segments[:, j : j + 3], site, n)
    fs.append(np.column_stack((f, np.full(len(f), site[5]))))
    ls.append(np.column_stack((e, np.full(len(e), site[5]))))
faces = np.vstack(fs).astype("f")


def road(z):
    t = max(0, z - 199)
    return (-0.275 * t * (1 - exp(-t / 134)) - 0.038 * t * sin(t / 860), 1.3, z)


track = []
for z in range(199, 9000, 8):
    for j in (-1, 0, 1):
        x, y, u = road(z)
        a, b, v = road(z + 8)
        track.append(
            [
                x + j * 4,
                y,
                u,
                a + j * 4,
                b,
                v,
                0.84 if j else 2.4,
                0.72 if j else 0.85,
                -1,
            ]
        )
edges = np.vstack(ls + [np.float32(track)]).astype("f")
