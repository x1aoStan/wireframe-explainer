import numpy as np
from scipy.ndimage import zoom, gaussian_filter
from scene import sites

rng = np.random.default_rng(157)
N = 1051


def noise(k):
    a = zoom(rng.normal(size=(k, k)).astype("f"), N / k, order=3)
    return a


z, x = np.mgrid[-15000:15000:1051j, -16500:13500:1051j].astype("f")


def dist(a, b):
    u = x - a[0]
    v = z - a[1]
    m = b[0] - a[0]
    n = b[1] - a[1]
    t = np.clip((u * m + v * n) / (m * m + n * n), 0, 1)
    return np.hypot(u - t * m, v - t * n)


# Winding valleys above the central plain
D = np.hypot((x + 1350) * 0.91, (z - 1740) * 0.97) - 2280
for end, start, width in [
    ((-2590, -2800), (-1510, 800), 520),
    ((-4010, -2530), (-1620, -910), 475),
    ((-1210, -1870), (-1350, -890), 490),
    ((-560, -950), (-1230, 680), 450),
    ((-220, -380), (-1400, 1250), 600),
    ((820, 60), (-960, 1410), 486),
    ((1920, 1250), (200, 1600), 432),
    ((-3570, 160), (-2880, 1540), 396),
    ((-2740, -240), (-2250, 700), 428),
    ((-6070, 2880), (-2450, 2350), 490),
    ((-2400, 8500), (-890, 2360), 895),
    ((-680, 5100), (-1690, 2790), 948),
    ((-5560, 3410), (-4360, 2080), 327),
    ((6000, -5700), (2500, -6730), 850),
    ((-13000, -5120), (-6200, -5400), 410),
    ((8600, 8380), (4260, 5620), 480),
]:
    D = np.minimum(D, dist(end, start) - width)
sd = gaussian_filter(D, 3)
force = np.full_like(D, 1e5)
for n, (_, cx, cz, r, s, *_) in enumerate(sites):
    force = np.minimum(
        force,
        dist(
            (cx - 161 * s * np.sin(r), cz - 161 * s * np.cos(r)),
            (cx + 370 * s * np.sin(r), cz + 370 * s * np.cos(r)),
        )
        - 185 * s,
    )
force = np.minimum(force, dist((0, 40), (-2490, 8990)) - 530)
rough = noise(18) * 132 + noise(33) * 89 + noise(66) * 47 + noise(148) * 19
dr = sd + rough * 1.52
r = np.clip((dr + 235) / 2350, 0, 1)
s = np.clip((force - 34) / 485, 0, 1)
s = s * s * (3 - 2 * s)
r = r * (2 - r)
f = (
    noise(11) * 127
    + noise(23) * 123
    + noise(47) * 70
    + noise(85) * 28
    + noise(155) * 15
    + noise(280) * 6
)
for k, a in [(20, 245), (38, 118), (70, 65), (145, 33), (245, 17)]:
    f += a * (0.67 - np.abs(noise(k)))
h = np.maximum(55, 625 + f) * r**1.35 * s
h *= 0.763 + 0.142 * np.cos((z + 4000) * 0.0005)
h *= 1.0 - 0.33 * np.exp(-(((x - 1500) / 2850) ** 2) - ((z + 4400) / 3500) ** 2)
h *= 1.0 - 0.36 * np.exp(-(((x - 2400) / 2200) ** 2) - ((z + 1450) / 2600) ** 2)
h = gaussian_filter(h, 1.26)
# The basin highlight follows the foot of the mountain, away from remote valleys
bc = np.minimum(sd, np.hypot((x + 1610) * 0.84, (z - 320) * 0.97) - 2090)
bc = np.minimum(bc, dist((-4790, 2310), (-1490, 770)) - 683)
bc = np.maximum(bc, np.hypot((x + 1700) * 0.85, z - 565) - 4590)
boundary = (
    gaussian_filter(bc, 9) + rough * 0.97 + noise(83) * 43 + noise(174) * 16 - 140
)
boundary = gaussian_filter(np.minimum(boundary, force - 179), 2.75)
from scipy.ndimage import binary_fill_holes

filled = binary_fill_holes(boundary < 0)
boundary = np.where(filled & (boundary >= 0), -50, boundary)
np.save("height.npy", np.stack((h, boundary), axis=2).astype("f"))
