import numpy as np
from math import *

faces = []
edges = []


# Material IDs: 0 stone, 1 gilt, 2 blue tile, 3 person, 4 court, 5-7 altar tiers.
def line(a, b, w=0.84, v=0.86, m=0):
    edges.append((*a, *b, w, v, m))


def poly(a, b, c, d, col=16, m=0):
    faces.extend([(*p, col, m) for p in (a, b, c, c, d, a)])


def path(points, w=0.84, v=0.86, m=0, close=False):
    for a, b in zip(points, points[1:] + points[: int(close)]):
        line(a, b, w, v, m)


def polar(r, y, a, x=0, z=0):
    return (x + r * sin(a), y, z + r * cos(a))


def loop(r, y, z=0, x=0, n=256):
    return [polar(r, y, i * tau / n, x, z) for i in range(n)]


def circle(r, y, w=1, v=0.85, m=0, z=0, x=0, n=256):
    path(loop(r, y, z, x, n), w, v, m, True)


def join(a, b, c, m=0):
    for i in range(len(a)):
        poly(a[i - 1], a[i], b[i], b[i - 1], c, m)


def cylinder(r, y, h, col=20, m=0, x=0, z=0, n=128, cap=True):
    a = loop(r, y, z, x, n)
    b = loop(r, y + h, z, x, n)
    join(a, b, col, m)
    if cap:
        join(b, [(x, y + h, z)] * n, col, m)


def local(x, y, z, ang, X=0, Z=0):
    return (X + x * cos(ang) + z * sin(ang), y, Z + z * cos(ang) - x * sin(ang))


def block(x, y, z, w, h, d, ang=0, c=24, e=0.7, v=0.75, m=0, X=0, Z=0):
    a = [
        local(x + i * w * 0.5, y, z + j * d * 0.5, ang, X, Z)
        for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    b = [(l, Y + h, k) for l, Y, k in a]
    join(a, b, c, m)
    poly(*b, c * 1.34, m)
    if e:
        path(b, e, v, m, True)
        for p, q in zip(a, b):
            line(p, q, e, v * 0.77, m)


def post(x, y, z, h, a, scale=1):
    X, _, Z = local(x, y, z, a)
    w = 0.194 * scale
    block(x, y, z, w, h, w, a, 44, 0.76, 0.87)
    block(x, y + h * 0.81, z, w * 1.32, w * 0.48, w * 1.32, a, 64, 0.65, 0.84)
    cylinder(w * 0.63, y + h, w * 0.25, 67, 0, X, Z, 8)
    ring = loop(w * 0.59, y + h + w * 0.22, Z, X, 8)
    tip = loop(w * 0.22, y + h + w * 0.91, Z, X, 8)
    join(ring, tip, 90)
    path(ring, 0.65, 0.75, 0, True)
    for j in range(0, 8, 2):
        line(ring[j], tip[j], 0.64, 1)
    path(tip, 0.7, 1, 0, True)


def stairs(a, y, r, width, h=1.68, run=3.2):
    u = width * 0.5

    def P(x, t, dy=0):
        return local(x, y - t * h + dy, r + t * run, a)

    for i in range(9):
        t = i / 9
        g = (i + 1) / 9
        A, B = P(-u, t), P(u, t)
        C, D = P(u, g, h / 9), P(-u, g, h / 9)
        poly(A, B, C, D, 20)
        poly(D, C, P(u, g), P(-u, g), 11)
        line(D, C, 0.93, 0.74)
    for s in [-1, 1]:
        x = s * u
        for f in [-0.12, 0.12]:
            A = P(x + f, 0, 0.2)
            B = P(x + f, 1, 0.2)
            poly(A, B, P(x + f, 1), P(x + f, 0, -h), 31)
            line(A, B, 1, 1)
        poly(
            P(x - 0.12, 0, 0.2),
            P(x + 0.12, 0, 0.2),
            P(x + 0.12, 1, 0.2),
            P(x - 0.12, 1, 0.2),
            42,
        )
        for t in [0, 1]:
            post(x, y - h * t, r + t * run, 0.92, a)
        for height in [0.34, 0.71, 0.79]:
            line(P(x, 0, height), P(x, 1, height), 0.82, 0.87)
        for i in range(1, 3):
            t = i / 3
            line(P(x, t, 0.24), P(x, t, 0.82), 0.84, 0.8)


def altar(k, r, y, panels):
    n = 512
    cylinder(r, y - 1.68, 1.68, 16, 0, n=n, cap=False)
    pts = loop(r, y, n=n)
    join(pts, [(0, y, 0)] * n, 0, 5 + k)
    for dr, dy, w, v in [
        (0, 0, 1.35, 1),
        (0.05, -0.13, 0.78, 0.77),
        (0.01, -0.37, 0.62, 0.35),
        (0.03, -1.38, 0.65, 0.47),
        (0.12, -1.58, 1, 0.77),
    ]:
        circle(r + dr, y + dy, w, v, n=n)
    for i in range(96 + 36 * k):
        a = i * tau / (96 + 36 * k)
        line(polar(r, y - 0.16, a), polar(r, y - 1.49, a), 0.47, 0.23)
    for side in range(4):
        a = side * pi / 2
        width = 4.35 + 0.48 * k
        stairs(a, y, r - 0.13, width)
        skip = asin(width * 0.5 / (r - 0.14))
        span = (pi * 0.5 - 2 * skip) / panels
        for j in range(panels):
            t = a + skip + j * span
            if j:
                post(0, y, r - 0.14, 0.97, t)

            def P(u, h, dr=0):
                return polar(r - 0.14 + dr, y + h, t + span * u)

            for i in range(3):
                u = i / 3
                v = u + 1 / 3
                poly(P(u, 0.15), P(v, 0.15), P(v, 0.67), P(u, 0.67), 24)
                for h, w, l in [
                    (0.126, 0.79, 0.65),
                    (0.23, 0.53, 0.4),
                    (0.59, 0.5, 0.47),
                    (0.69, 1, 0.97),
                    (0.766, 0.74, 0.81),
                ]:
                    line(P(u, h), P(v, h), w, l)
            for u in [0.13, 0.87]:
                line(P(u, 0.23), P(u, 0.59), 0.5, 0.43)


for k in range(3):
    altar(k, 12 + 8 * k, -1.68 * k, [14, 22, 32][k])
floor = -5.04
# Central stone
cylinder(0.425, 0, 0.035, 61, 1, n=112)
circle(0.427, 0.039, 1.6, 1.41, 1, n=112)
circle(0.378, 0.04, 0.7, 0.72, 1, n=112)


# Small gilded sculptural visitor
def body(sections):
    prior = None
    for x, y, z, rx, rz in sections:
        s = [
            (x + sin(t * tau / 24) * rx, y, z + cos(t * tau / 24) * rz)
            for t in range(24)
        ]
        if prior:
            join(prior, s, 1, 3)
        prior = s


for j in (-1, 1):
    body(
        [
            (j * x, y, z, u, v)
            for x, y, z, u, v in [
                (0.125, 0.038, 0.046, 0.043, 0.105),
                (0.126, 0.066, 0.05, 0.063, 0.135),
                (0.13, 0.11, 0.025, 0.06, 0.111),
                (0.13, 0.15, -0.009, 0.049, 0.062),
                (0.12, 0.34, -0.015, 0.066, 0.089),
                (0.103, 0.49, 0.015, 0.07, 0.078),
                (0.09, 0.81, 0, 0.087, 0.103),
                (0.081, 0.945, 0, 0.097, 0.12),
            ]
        ]
    )
    body(
        [
            (j * x, y, z, u, v)
            for x, y, z, u, v in [
                (0.256, 0.73, 0.071, 0.018, 0.024),
                (0.261, 0.799, 0.065, 0.04, 0.052),
                (0.259, 0.888, 0.045, 0.037, 0.041),
                (0.263, 1.024, 0.006, 0.054, 0.055),
                (0.26, 1.115, -0.014, 0.058, 0.06),
                (0.221, 1.30, 0, 0.065, 0.078),
                (0.19, 1.397, 0, 0.069, 0.07),
                (0.158, 1.44, 0, 0.032, 0.039),
            ]
        ]
    )
body(
    [
        (0, y, z, u, v)
        for y, z, u, v in [
            (0.805, 0, 0.13, 0.099),
            (0.86, 0, 0.186, 0.123),
            (0.96, 0, 0.17, 0.112),
            (1.10, 0, 0.148, 0.106),
            (1.32, 0, 0.205, 0.132),
            (1.405, 0, 0.214, 0.097),
            (1.464, 0, 0.081, 0.067),
            (1.53, 0, 0.064, 0.061),
            (1.54, 0.012, 0.092, 0.095),
            (1.617, 0.017, 0.113, 0.121),
            (1.70, 0, 0.104, 0.11),
            (1.756, 0, 0.07, 0.074),
            (1.78, 0, 0.002, 0.002),
        ]
    ]
)


# Surrounding altar walls with gates on four axes
def lintel(a, z, y, w):
    for i in range(-3, 4):
        xx = i * w / 6
        h = 2.38 + (0.65 if abs(i) <= 1 else 0)
        block(xx, y, z, 0.29, h, 0.34, a, 57, 1.05, 1.15)
        block(xx, y + h, z, 0.46, 0.29, 0.46, a, 79, 0.81, 1)
        line(local(xx, y + h + 0.25, z, a), local(xx, y + h + 0.72, z, a), 1.34, 1)
    for i in [-1, 0, 1]:
        h = 2.06 + (0.64 if not i else 0)
        block(i * w / 3, y + h, z, w / 3 + 0.36, 0.21, 0.5, a, 66, 0.97, 1)


for j in range(4):
    a = pi / 2 * j
    for r in [56, 76]:
        lintel(a, r, floor, 10)
    for i in range(96):
        p = a + 0.09 + i * (pi / 2 - 0.18) / 96
        q = p + (pi / 2 - 0.18) / 96
        A = polar(56, floor, p)
        B = polar(56, floor, q)
        C = polar(56, floor + 1.72, q)
        D = polar(56, floor + 1.72, p)
        poly(A, B, C, D, 16)
        line(A, B, 0.9, 0.52)
        line(C, D, 1.14, 0.74)
        line(polar(56, floor + 1.5, p), polar(56, floor + 1.5, q), 0.67, 0.39)
    for s in [-1, 1]:
        block(s * 40.5, floor, 76, 71, 1.9, 0.58, a, 17, 0.93, 0.56)
        line(local(s * 5, floor, 76, a), local(s * 76, floor, 76, a), 1, 0.36)


# Imperial Vault courtyard and the distant roof on the axis
def pavilion(z, r, k=1):
    y = floor
    for j in range(k):
        rr = r * (1.64 - j * 0.17)
        cylinder(rr, y, 1.21, 38, 0, 0, z)
        for h in [0, 0.88, 1.21]:
            circle(rr, y + h, 1, 0.97, z=z)
        y += 1.21
    cylinder(r, y, r * 0.87, 25, 1, 0, z, 64)
    for j in range(20):
        a = j * tau / 20
        X, Y, Z = polar(r, y, a, 0, z)
        block(0, y, r, 0.33, r * 0.87, 0.37, a, 58, 0.85, 0.87, 1, 0, z)
        line((X, Y, Z), (X, Y + r * 0.87, Z), 0.92, 0.87, 1)
    for i in range(k):
        h = y + r * (0.86 + i * 0.38)
        R = r * (1.39 - i * 0.13)

        def cap(t):
            return loop(
                max(0.01, R * (1 - t)), h + r * (0.34 * t + 0.95 * t * t), z, n=96
            )

        for t0 in [0.03, 0.08, 0.12, 0.16, 0.29, 0.45, 0.61]:
            path(cap(t0), 0.7, 0.59, 2, True)
        for b in range(14):
            u = cap(b / 14)
            v = cap((b + 1) / 14)
            join(u, v, 72 - b, 2)
            for l in range(0, 96, 3):
                line(u[l], v[l], 0.8, 0.86, 2)
        circle(R, h, 1.44, 1.35, 1, z)
        circle(R * 0.97, h - 0.27, 1, 0.96, 1, z)
        circle(R * 0.88, h - 0.52, 0.94, 0.85, 0, z)
        for j in range(40):
            a = j * tau / 40
            line(
                polar(R * 0.71, h - 0.9, a, 0, z),
                polar(R * 0.94, h - 0.17, a, 0, z),
                0.8,
                0.93,
                1,
            )
    h += 1.27 * r
    cylinder(0.65, h, 1.5, 105, 1, 0, z, 12)
    for j in range(3):
        circle(0.87 - 0.18 * j, h + 0.5 * j, 1.3, 1.2, 1, z)
    line((0, h, z), (0, h + 3.15, z), 2, 1.65, 1)


cen = -179
pavilion(cen, 7.65, 1)
for j in range(6):
    block(0, floor + 0.20 * j, cen + 15.0 - j * 0.58, 4, 0.2, 0.62, c=31, e=0.94)
for j in range(42):
    a = tau * j / 42
    if j > 1 and j < 41:
        block(0, floor + 1.2, 12.3, 0.19, 0.95, 0.19, a, 58, 0.68, 0.95, 0, 0, cen)
        if j < 40:
            line(
                polar(12.3, floor + 1.96, a, 0, cen),
                polar(12.3, floor + 1.96, a + tau / 42, 0, cen),
                1.0,
                1.0,
            )
pavilion(-460, 14, 3)
for Y in [0, 2.68, 3.11]:
    circle(39, floor + Y, 0.99, 0.66, 0, cen)
cylinder(39, floor, 3.1, 13, 0, 0, cen, 256, False)
for x in (-19, 19):
    for b in range(6):
        block(
            x - copysign(4.06, x),
            floor,
            cen - 3 + 4 * b,
            0.12,
            3.6,
            2.64,
            c=10,
            e=0.99,
            v=0.86,
        )
    block(x, floor, cen + 7, 8, 4.5, 26, c=27, e=0.9)
    for side in (-1, 1):
        A = (x + side * 5, floor + 4.4, cen - 7)
        B = (x + side * 5, floor + 4.4, cen + 21)
        C = (x, floor + 8.5, cen + 21)
        D = (x, floor + 8.5, cen - 7)
        poly(A, B, C, D, 68, 2)
        path([A, B, C, D], 1, 0.94, 0, True)
        for j in range(14):
            line((A[0], A[1], A[2] + 2 * j), (D[0], D[1], D[2] + 2 * j), 0.85, 0.81, 2)
block(0, floor, cen + 39, 14, 5, 4, c=35, e=1.16)
for side in [-1, 1]:
    A = (-8.2, floor + 4.9, cen + 39 + side * 3.8)
    B = (8.2, floor + 4.9, cen + 39 + side * 3.8)
    C = (6.2, floor + 7.1, cen + 39)
    D = (-6.2, floor + 7.1, cen + 39)
    poly(A, B, C, D, 40, 2)
    path([A, B, C, D], 1.25, 1.04, 0, True)
for x in (-4, 0, 4):
    block(x, floor, cen + 41.1, 2.26, 2.7, 0.38, c=6, e=0)
    curve = [
        (
            x + cos(j * pi / 20) * 1.13,
            floor + 2.7 + sin(j * pi / 20) * 1.13,
            cen + 41.33,
        )
        for j in range(21)
    ]
    for j in range(20):
        poly(
            curve[j],
            curve[j + 1],
            (x, floor + 2.7, cen + 41.33),
            (x, floor + 2.7, cen + 41.33),
            4,
        )
    path(
        [(x + 1.13, floor, cen + 41.33)] + curve + [(x - 1.13, floor, cen + 41.33)],
        1.15,
        1.02,
    )
for s in [-1, 1]:
    for x in [4.55, 5.45]:
        line((s * x, floor, cen + 16), (s * x, floor, cen + 38), 0.8, 0.53)
    line((s * 5, floor, cen - 39), (s * 5, floor, -460), 1, 0.52)
    line((s * 6, floor, cen - 39), (s * 6, floor, -460), 0.8, 0.32)
poly(
    (-700, floor - 0.025, -700),
    (700, floor - 0.025, -700),
    (700, floor - 0.025, 700),
    (-700, floor - 0.025, 700),
    0,
    4,
)
faces = np.float32(faces)
edges = np.float32(edges)
