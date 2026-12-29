"""地毯：旧玫瑰色的波斯风小地毯，中间一个菱形图案，两头有流苏。

本地坐标：原点在地毯中心，长边沿 x。
"""

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import noise3
from lib.sprite import from_result

# ---- 可调参数 ----
HALF_L = 48       # 半长（沿 x）
HALF_W = 39       # 半宽（沿 y）
THICK = 1
FRINGE = 3        # 流苏长度
SEED = 41


def rug(h):
    x, y, z = h.p
    if h.n[2] < 0.5:
        return 'ROSE', 1.2, 0
    e = min(HALF_L - abs(x), HALF_W - abs(y))
    wear = (noise3(x * 0.15, y * 0.15, 0, SEED) - 0.5) * 0.9
    lv = 0.4 + intensity(h) * 3.6 + wear
    if e < 2.5:
        return 'ROSE', lv - 1.4, 0.6
    if e < 5:
        if (x + y) % 4 < 1.2 or (x - y) % 4 < 1.2:
            return 'ROSE', lv - 0.3, 0.6
        return 'LINEN', lv + 0.6, 0.6
    if e < 6.5:
        return 'ROSE', lv - 1.0, 0.6
    m = abs(x) / 30 + abs(y) / 23   # 中间菱形，和地毯一起按比例放大
    if m < 0.14:
        return 'SAGE', lv - 0.2, 0.6
    if m < 0.45:
        return 'ROSE', lv + 1.2, 0.6
    if m < 0.55:
        return 'ROSE', lv - 0.8, 0.6
    if m < 0.9:
        return 'LINEN', lv - 0.2, 0.6
    if m < 1.0:
        return 'ROSE', lv - 0.9, 0.6
    cx, cy = HALF_L - 13, HALF_W - 12
    if abs(abs(x) - cx) + abs(abs(y) - cy) < 4:
        return 'SAGE', lv - 0.4, 0.6
    return 'ROSE', lv, 0.6


def fringe(h):
    return 'LINEN', 2.2 + intensity(h) * 2.6, 0.3


def sdf_fringe(p):
    x, y, z = p
    yr = (y + HALF_W) % 2 - 1
    ends = abs(abs(x) - HALF_L - FRINGE / 2) - FRINGE / 2
    return max(abs(yr) - 0.45, ends, abs(z - 0.3) - 0.3, abs(y) - (HALF_W - 1.5))


def build():
    parts = [
        Part('rug', rug, box=((-HALF_L, -HALF_W, 0), (HALF_L, HALF_W, THICK)), outline=None, shadow=False),
        Part('fringe', fringe, sdf=sdf_fringe,
             aabb=((-HALF_L - FRINGE, -HALF_W, 0), (HALF_L + FRINGE, HALF_W, 0.6)), shadow=False),
    ]
    return from_result('rug', render(parts, margin=1, seed=SEED), layer='rug')
