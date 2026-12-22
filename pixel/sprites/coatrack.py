"""卧室门边的木衣帽架，挂着 Faye 的条纹围巾（米白、蓝绿、灰黑、淡粉交替）和米白色斜挎包。
她出门时围巾和包跟着不见（单独一层，前端按 hideWhen 藏起来）。

本地坐标：原点在衣帽架底座中心的地面。
"""

import functools
import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import capsule, lathe_z, round_box
from lib.sprite import Sprite, cutout, from_result

# ---- 可调参数 ----
POLE = [5.0, 4.6, 3.6, 2.4, 1.6, 1.3] + [1.2] * 66 + [1.4, 1.8, 1.6, 1.2, 0.6]   # 旋出来的立柱，从下往上
HOOK_Z = 68                         # 挂钩高度
HOOKS = [0.0, math.pi / 2, math.pi, -math.pi / 2]   # 挂钩朝向：+x、+y（朝房间的两只）、-x、-y
HOOK_LEN = 5

# 围巾：搭在朝 +y 的挂钩上，前后两片垂下来，前片短、后片长，末端有流苏
SCARF_W = 5.6                       # 每片的宽（沿 x）
SCARF_T = 0.7                       # 厚度的一半
SCARF_FRONT = (6.6, 0.8, 42)        # 前片：y、x 偏移、下端高度
SCARF_BACK = (4.4, -1.4, 33)        # 后片
SCARF_TOP = HOOK_Z + 2.2
STRIPE = 2.2                        # 每道条纹的宽
STRIPES = [('FLUFF', 5.2), ('TEAL', 3.4), ('FLUFF', 5.2), ('GRAY', 1.4), ('FLUFF', 5.2), ('PINK', 5.0)]

# 斜挎包：长带子挂在朝 +x 的挂钩上，包身垂到半腰
BAG = (9.5, 2.0, 41)                # 包身中心 x, y, z
BAG_HALF = (5.2, 2.0, 4.4)
STRAP_R = 0.45
SEED = 53


def sdf_pole(p):
    return lathe_z(p, 0, 0, 0, POLE)


def sdf_hooks(p):
    d = 1e9
    for a in HOOKS:
        c, s = math.cos(a), math.sin(a)
        d = min(d, capsule(p, (c * 1, s * 1, HOOK_Z - 2), (c * HOOK_LEN, s * HOOK_LEN, HOOK_Z + 1.5), 0.7))
    return d


def _strip(p, y, dx, bottom):
    x, py, z = p
    return round_box(p, (dx, y, (bottom + SCARF_TOP) / 2), (SCARF_W / 2, SCARF_T, (SCARF_TOP - bottom) / 2), 0.5)


def sdf_scarf(p):
    fy, fx, fb = SCARF_FRONT
    by, bx, bb = SCARF_BACK
    fold = capsule(p, (min(fx, bx) - SCARF_W / 2 + 0.6, (fy + by) / 2, SCARF_TOP - 0.6),
                   (max(fx, bx) + SCARF_W / 2 - 0.6, (fy + by) / 2, SCARF_TOP - 0.6), (fy - by) / 2 + SCARF_T)
    fold = max(fold, (SCARF_TOP - 4) - p[2])   # 只要搭在挂钩上的那道弯
    return min(_strip(p, fy, fx, fb), _strip(p, by, bx, bb), fold)


def scarf(h):
    x, y, z = h.p
    fy, _, fb = SCARF_FRONT
    _, _, bb = SCARF_BACK
    bottom = fb if y > (fy + SCARF_BACK[0]) / 2 else bb
    if z < bottom + 2.5:
        lv = 3.0 + intensity(h) * 3.0
        return 'FLUFF', lv - (1.4 if int(x * 2) % 2 else 0), 0.2   # 流苏
    ramp, top = STRIPES[int((SCARF_TOP - z) // STRIPE) % len(STRIPES)]
    lv = top - 2.4 + intensity(h) * 2.6
    return ramp, lv, 0.3


def sdf_bag(p):
    bx, by, bz = BAG
    hx, hy, hz = BAG_HALF
    body = round_box(p, BAG, BAG_HALF, 1.4)
    hook = (HOOK_LEN - 0.6, 0, HOOK_Z + 1)
    straps = min(capsule(p, hook, (bx - hx + 0.8, by, bz + hz - 0.4), STRAP_R),
                 capsule(p, hook, (bx + hx - 0.8, by, bz + hz - 0.4), STRAP_R))
    return min(body, straps)


def bag(h):
    x, y, z = h.p
    bx, by, bz = BAG
    hx, hy, hz = BAG_HALF
    lv = 2.2 + intensity(h) * 4.0
    if z > bz + hz + 0.5:
        return 'LINEN', lv - 1.4, 0.2   # 带子
    front = h.n[1] > 0.5
    if front and abs(z - (bz + 0.6)) < 0.5:
        lv -= 1.6   # 翻盖的下沿
    if front and abs(x - bx) < 0.7 and bz - 0.2 < z < bz + 1.2:
        return 'LANTERN', 4.6, 0   # 金色搭扣
    return 'LINEN', lv, 0.3


def wood(h):
    return 'WOOD', 1.0 + intensity(h) * 5.0, 0.4


@functools.lru_cache(maxsize=None)
def scene(with_things=True):
    parts = [
        Part('pole', wood, sdf=sdf_pole, aabb=((-5.5, -5.5, 0), (5.5, 5.5, len(POLE))), outline=(0, 2)),
        Part('hooks', wood, sdf=sdf_hooks, aabb=((-6, -6, HOOK_Z - 3), (6, 6, HOOK_Z + 3)), outline=(0, 2)),
    ]
    if with_things:
        bx, by, bz = BAG
        hx, hy, hz = BAG_HALF
        parts += [
            Part('things_scarf', scarf, sdf=sdf_scarf,
                 aabb=((-5, 2.5, SCARF_BACK[2] - 1), (5, 8.5, SCARF_TOP + 1)), outline=(0, 2)),
            Part('things_bag', bag, sdf=sdf_bag,
                 aabb=((bx - hx - 1, -1, bz - hz - 1), (bx + hx + 1, by + hy + 1, HOOK_Z + 3)), outline=(0, 2)),
        ]
    return render(parts, margin=2, seed=SEED,
                  floor_shadow=dict(alpha=100, ao=4.0, ao_strength=0.7, cast=0.4, pad=6))


def build():
    full, bare = scene(True), scene(False)
    out = from_result('coatrack', bare)
    (things,), anchor = cutout([full], 'things')
    out.append(Sprite('coatrack_things', things, anchor, z_bias=1, meta={'hideWhen': 'away'}))
    return out
