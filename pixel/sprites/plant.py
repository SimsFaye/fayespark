"""墙角的琴叶榕：陶土盆 + 一根主干上交错长出的大叶子。叶子只朝房间里长，不穿墙。

本地坐标：原点在花盆底面中心。
"""

import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import capsule, lathe_z
from lib.sprite import from_result

# ---- 可调参数 ----
POT_PROFILE = [5.4, 5.6, 5.8, 6.0, 6.2, 6.4, 6.5, 6.7, 6.8, 7.0, 7.1, 7.2, 7.3, 7.6, 7.7, 7.6]
TRUNK_TOP = (1.0, 2.0, 62)
LEAVES = 12
LEAF_LEN = 9.5
LEAF_W = 6.0
LEAF_FAN = (5, 125)     # 叶子朝向的角度范围（度，0 = +x，90 = +y）；朝 -y 会长进右墙
SEED = 53

pot_top = len(POT_PROFILE) - 1


def _leaf_frames():
    out = []
    lo, hi = LEAF_FAN
    for k in range(LEAVES):
        t = (k + 0.5) / LEAVES
        z = 22 + t * (TRUNK_TOP[2] - 20)
        ang = math.radians(lo + ((k * 67) % (hi - lo)))
        tilt = math.radians(35 - 25 * t)  # 下面的叶子平一点，上面的翘一点
        base = (TRUNK_TOP[0] * t, TRUNK_TOP[1] * t, z)
        a = (math.cos(ang) * math.cos(tilt), math.sin(ang) * math.cos(tilt), math.sin(tilt))
        b = (-math.sin(ang), math.cos(ang), 0.0)
        c = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
        size = LEAF_LEN * (1.05 - 0.25 * t)
        center = tuple(base[i] + a[i] * size * 0.95 for i in range(3))
        out.append((center, a, b, c, size, base))
    return out


LEAF_FRAMES = _leaf_frames()


def _leaf_local(p, f):
    center, a, b, c, _, _ = f
    d = (p[0] - center[0], p[1] - center[1], p[2] - center[2])
    dot = lambda v: d[0] * v[0] + d[1] * v[1] + d[2] * v[2]
    return dot(a), dot(b), dot(c)


def sdf_leaves(p):
    best = 1e9
    for f in LEAF_FRAMES:
        size = f[4]
        la, lb, lc = _leaf_local(p, f)
        lc -= 0.04 * lb * lb  # 叶子两边微微往下卷
        ra, rb, rc = size, LEAF_W * size / LEAF_LEN, 0.7
        k0 = math.sqrt((la / ra) ** 2 + (lb / rb) ** 2 + (lc / rc) ** 2)
        k1 = math.sqrt((la / ra ** 2) ** 2 + (lb / rb ** 2) ** 2 + (lc / rc ** 2) ** 2)
        d = k0 * (k0 - 1) / k1 if k1 else -rc
        best = min(best, d)
    return best


def sdf_stems(p):
    d = capsule(p, (0, 0, pot_top - 2), TRUNK_TOP, 1.1)
    for f in LEAF_FRAMES:
        center, a = f[0], f[1]
        start = tuple(center[i] - a[i] * f[4] for i in range(3))
        d = min(d, capsule(p, f[5], start, 0.5))
    return d


def sdf_pot(p):
    return lathe_z(p, 0, 0, 0, POT_PROFILE)


def leaf(h):
    lv = 1.6 + intensity(h) * 4.8
    for f in LEAF_FRAMES:
        la, lb, lc = _leaf_local(h.p, f)
        if abs(lc) < 1.5 and abs(la) <= f[4] * 1.02 and abs(lb) < 0.45:
            return 'LEAF', lv - 1.1, 0.4  # 叶脉
    return 'LEAF', lv, 0.5


def stem(h):
    return 'WOOD', 0.8 + intensity(h) * 2.6, 0.3


def pot(h):
    z = h.p[2]
    if h.n[2] > 0.6 and z > pot_top - 1:
        return 'SOOT', 3.0, 0.5  # 盆土
    lv = 1.2 + intensity(h) * 4.6
    if pot_top - 3 < z < pot_top - 2:
        lv -= 1.0  # 盆沿下的一道线
    return 'CLAY', lv, 0.4


def build():
    parts = [
        Part('pot', pot, sdf=sdf_pot, aabb=((-8, -8, 0), (8, 8, pot_top + 0.5)), outline=(0, 2)),
        Part('stems', stem, sdf=sdf_stems, aabb=((-18, -4, pot_top - 3), (18, 22, TRUNK_TOP[2] + 2)), outline=(0, 1)),
        Part('leaves', leaf, sdf=sdf_leaves, aabb=((-20, -4, 14), (20, 24, TRUNK_TOP[2] + 12)),
             outline=(0, 3)),
    ]
    res = render(parts, margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=5.0, ao_strength=0.8, cast=0.35, pad=6))
    return from_result('plant', res)
