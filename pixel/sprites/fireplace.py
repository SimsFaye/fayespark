"""右墙上的砖砌壁炉：炉前石板、拱形炉口、木头壁炉架、抹灰烟囱壁，炉膛里有柴，火焰是 8 帧循环动画。

本地坐标：原点在右墙面（y=0）上、壁炉中线的地面处，x 沿墙，y 朝房间里，z 向上。
"""

import math

from lib import iso, palette
from lib.render import Part, render
from lib.shade import dither, intensity
from lib.shape import box, capsule, hash01, noise3
from lib.sprite import Sprite, from_result, paint, sheet

# ---- 可调参数 ----
HALF_W = 30           # 砖砌部分半宽
DEPTH = 13            # 砖砌部分凸出墙面的深度
MANTEL_Z = 66         # 壁炉架底面高度
OPEN_HW = 15          # 炉口半宽
OPEN_Z = 32           # 炉口直边的高度，上面再加一段拱
ARCH_H = 7
BACK = 3              # 炉膛后壁离墙面的距离
HEARTH = (34, 22)     # 炉前石板半宽、深度
BREAST_HW = 25        # 烟囱壁半宽
BREAST_D = 8
WALL_H = 170
BRICK_L, BRICK_H = 10, 5
SEED = 31

FIRE_FRAMES = 8
FIRE_MS = 110
FIRE_PLANE_Y = 7      # 火焰画在这个平面上
FIRE_BASE = 7         # 火焰底部高度
FIRE_H = 24           # 火焰最高


def _in_opening(x, z, pad=0.0):
    if abs(x) > OPEN_HW + pad:
        return False
    if z <= OPEN_Z + pad:
        return True
    return (x / (OPEN_HW + pad)) ** 2 + ((z - OPEN_Z) / (ARCH_H + pad)) ** 2 <= 1


def sdf_body(p):
    x, y, z = p
    outer = box(p, (0, DEPTH / 2, MANTEL_Z / 2), (HALF_W, DEPTH / 2, MANTEL_Z / 2))
    # 炉口：直边 + 椭圆拱，往里挖到后壁
    straight = box(p, (0, (BACK + DEPTH + 2) / 2, OPEN_Z / 2 + 1), (OPEN_HW, (DEPTH + 2 - BACK) / 2, OPEN_Z / 2 + 1))
    arch = max((math.hypot(x / OPEN_HW, (z - OPEN_Z) / ARCH_H) - 1) * ARCH_H, BACK - y)
    hole = min(straight, arch)
    return max(outer, -hole)


LOGS = [((-10, 7, 4.2), (9, 9.5, 4.2), 2.6), ((-8, 10.5, 4.0), (11, 6.5, 3.8), 2.3), ((-6, 8, 8.2), (7, 8.6, 8.4), 2.2)]


def sdf_logs(p):
    return min(capsule(p, a, b, r) for a, b, r in LOGS)


def _brick(u, z, i, j, lv):
    row = math.floor(z / BRICK_H)
    off = (row % 2) * BRICK_L / 2
    col = math.floor((u + off) / BRICK_L)
    if z - row * BRICK_H < 1 or (u + off) - col * BRICK_L < 1:
        return 'CREAM', lv - 0.6, 0.4  # 灰缝
    return 'BRICK', lv + (hash01(row, col, 0, SEED) - 0.5) * 1.2, 0.5


def body(h):
    x, y, z = h.p
    n = h.n
    if y < DEPTH - 0.4 and _in_opening(x, z, 0.4):
        return 'SOOT', 1.0 + intensity(h) * 3 + (noise3(x * 0.3, y * 0.3, z * 0.3, SEED) - 0.5), 0.6
    lv = 1.8 + intensity(h) * 4.0
    if n[2] > 0.5:
        return 'BRICK', lv + 0.8, 0.3
    return _brick(x if n[1] > 0.5 else y, z, h.i, h.j, lv)


def logs(h):
    if h.n[2] > 0.4 and noise3(h.p[0] * 0.5, h.p[1] * 0.5, 0, SEED) > 0.45:
        return 'FIRE', 1.0 + noise3(h.p[0], h.p[1], 1, SEED) * 1.6, 0.6  # 炭火
    return 'WOOD', 0.6 + intensity(h) * 2.4, 0.5


def hearth(h):
    x = h.p[0]
    lv = 2.2 + intensity(h) * 3.2
    if h.n[2] > 0.5 and abs((x + HEARTH[0]) % 17) < 0.8:
        lv -= 1.2  # 石板接缝
    return 'GRAY', lv, 0.5


def mantel(h):
    return 'WOOD', 1.2 + intensity(h) * 4.8, 0.4


def breast(h):
    if h.n[2] > 0.5:
        return 'WOOD', 4.6, 0.5  # 和墙顶封边接上
    x, _, z = h.p
    lv = 3.0 + intensity(h) * 2.4 - 0.5 * (z - MANTEL_Z) / (WALL_H - MANTEL_Z)
    return 'CREAM', lv, 0.6


def _parts():
    hw, hd = HEARTH
    return [
        Part('hearth', hearth, box=((-hw, 0, 0), (hw, hd, 2.5)), outline=(0, 2), shadow=False),
        Part('body', body, sdf=sdf_body, aabb=((-HALF_W, 0, 2.5), (HALF_W, DEPTH, MANTEL_Z)), outline=(0, 2)),
        Part('logs', logs, sdf=sdf_logs, aabb=((-13, 3, 1), (14, 13.5, 11)), outline=(0, 1)),
        Part('mantel', mantel, box=((-HALF_W - 5, 0, MANTEL_Z), (HALF_W + 5, DEPTH + 4, MANTEL_Z + 5)),
             outline=(0, 2), shadow=False),
        Part('mantel_lip', mantel, box=((-HALF_W - 2, 0, MANTEL_Z - 2.5), (HALF_W + 2, DEPTH + 1.5, MANTEL_Z)),
             outline=(0, 2), shadow=False),
        Part('breast', breast, box=((-BREAST_HW, 0, MANTEL_Z + 5), (BREAST_HW, BREAST_D, WALL_H)),
             outline=(1, 2), shadow=False),
    ]


def _flame(x, z, t, seed):
    """t ∈ [0, 1)，首尾相接。返回 0..1 的火焰强度。"""
    hgt = (z - FIRE_BASE) / FIRE_H
    if hgt < -0.15 or hgt > 1:
        return 0.0
    width = 12.5 * max(0.0, 1 - max(hgt, 0)) ** 0.7
    if width <= 0:
        return 0.0
    base = 1 - abs(x) / width
    # 两段向上流动的噪声交叉淡化，第 0 帧和第 N 帧完全一样
    k = 3.0
    n0 = noise3(x * 0.3, z * 0.22 - t * k, 0, seed)
    n1 = noise3(x * 0.3, z * 0.22 - (t - 1) * k, 0, seed)
    n = n0 * (1 - t) + n1 * t
    f = base * 1.25 - hgt * 0.55 - (1 - n) * 0.75
    return max(0.0, f)


def _fire_frames(res):
    xs = (-OPEN_HW, OPEN_HW)
    zs = (0, OPEN_Z + ARCH_H)
    pts = [iso.to_screen(x, FIRE_PLANE_Y, z) for x in xs for z in zs]
    umin, vmin = math.floor(min(p[0] for p in pts)), math.floor(min(p[1] for p in pts))
    w = math.ceil(max(p[0] for p in pts)) - umin
    h = math.ceil(max(p[1] for p in pts)) - vmin

    frames = []
    for k in range(FIRE_FRAMES):
        t = k / FIRE_FRAMES

        def px(u, v, i, j):
            name, ramp = res.at(u, v)
            if not (ramp == 'SOOT' or name == 'logs'):
                return None  # 只画在炉口里能看见的地方
            x, z = iso.right_wall_point(u, v, FIRE_PLANE_Y)
            f = _flame(x, z, t, SEED)
            if f < 0.08:
                return None
            return palette.pick('FIRE', max(1, dither(f * 7.5, i, j))) + (255,)

        frames.append(paint(umin, vmin, w, h, px))
    return sheet(frames), (-umin, -vmin)


def build():
    res = render(_parts(), margin=1, seed=SEED)
    fire_img, fire_anchor = _fire_frames(res)
    glow = iso.to_screen(0, FIRE_PLANE_Y, FIRE_BASE + 8)
    out = from_result('fireplace', res, meta={'points': {'light': [glow]}})
    out.append(Sprite('fire', fire_img, fire_anchor, z_bias=1, frames=FIRE_FRAMES, frame_ms=FIRE_MS))
    return out
