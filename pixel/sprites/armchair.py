"""单人沙发：米白羊羔绒、拉扣靠背、亚麻底座、木质旋腿。

参考 ~/Desktop/fayespark_idea/sofachair.jpg。
本地坐标：原点在沙发底面中心，正面朝 +x（屏幕右下），宽度沿 y，z 向上。
"""

import functools
import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import capsule, lathe_z, noise3, round_box
from lib.sprite import Sprite, cutout, from_result

# ---- 可调参数 ----
W = 52            # 总宽（沿 y）
D = 46            # 总深（沿 x）
LEG_H = 8         # 腿高
LEG_PROFILE = [1.3, 1.2, 1.5, 2.0, 1.6, 2.2, 2.5, 1.8, 2.3, 2.3]  # 旋腿半径，从下往上
BASE_H = 10       # 亚麻底座高
SEAT_H = 11       # 坐垫厚
ARM_H = 22        # 扶手亚麻部分高（从底座底部算）
ARM_T = 10        # 扶手宽
ROLL_R = 6        # 扶手顶上羊羔绒卷的半径
BACK_T = 12       # 靠背厚
BACK_H = 38       # 靠背高（从底座顶部算）
BACK_CURVE = 0.012  # 靠背顶部两侧往下弯的程度
TUFT_DEPTH = 2.4  # 拉扣处凹陷的深度
TUFT_SIGMA = 2.6
FUZZ = 0.7        # 羊羔绒表面毛边起伏
FUZZ_FREQ = 0.75
SEED = 7

FLUFF_LEVEL = (0.8, 5.6)   # 色阶 = a + 受光 * b
LINEN_LEVEL = (0.8, 5.2)
WOOD_LEVEL = (0.8, 5.2)

z_base = LEG_H
z_seat = LEG_H + BASE_H
back_x = -D / 2 + BACK_T / 2
back_cz = z_seat + BACK_H / 2

# 拉扣位置（靠背正面上的 y, z），隔行错开
BUTTONS = []
for r, bz in enumerate((z_seat + 11, z_seat + 20, z_seat + 29)):
    off = 0 if r % 2 == 0 else 4.25
    by = -W / 2 + 8 + off
    while by < W / 2 - 7:
        BUTTONS.append((by, bz))
        by += 8.5


def fuzzy(smooth):
    """羊羔绒：外形用平滑的距离场，表面加一圈噪声毛边。"""
    def f(p):
        d = smooth(p)
        if d > FUZZ + 1:
            return d
        n = noise3(p[0] * FUZZ_FREQ, p[1] * FUZZ_FREQ, p[2] * FUZZ_FREQ, SEED)
        return d - (n - 0.5) * 2 * FUZZ
    return f


def _nearest_button(y, z):
    return min((y - by) ** 2 + (z - bz) ** 2 for by, bz in BUTTONS)


def sdf_back(p):
    x, y, z = p
    q = (x, y, z + BACK_CURVE * y * y)
    d = round_box(q, (back_x, 0, back_cz), (BACK_T / 2, W / 2 - 1, BACK_H / 2), 6)
    if d < 4:
        front = max(0.0, min(1.0, (x - back_x) / 5))
        d2 = _nearest_button(y, z)
        d -= front * TUFT_DEPTH * (1 - math.exp(-d2 / (2 * TUFT_SIGMA ** 2)))
    return d


def sdf_seat(p):
    x, y, z = p
    d = round_box(p, (2.5, 0, z_seat + SEAT_H / 2), (D / 2 - 3.5, W / 2 - ARM_T + 0.5, SEAT_H / 2), 4)
    d -= 1.0 * max(0.0, 1 - (y / (W / 2)) ** 2) * max(0.0, 1 - ((x - 2.5) / (D / 2)) ** 2)  # 中间鼓一点
    return d


def sdf_roll(side):
    yc = side * (W / 2 - ARM_T / 2)
    zc = z_base + ARM_H + 1
    a, b = (-D / 2 + ROLL_R, yc, zc), (D / 2 - ROLL_R / 2, yc + side * 0.5, zc)
    return lambda p: capsule(p, a, b, ROLL_R)



def sdf_arm(side):
    c = (0.5, side * (W / 2 - ARM_T / 2), z_base + ARM_H / 2)
    h = (D / 2 - 1, ARM_T / 2, ARM_H / 2)
    return lambda p: round_box(p, c, h, 2)


def sdf_base(p):
    return round_box(p, (0, 0, z_base + BASE_H / 2), (D / 2 - 1.5, W / 2 - 1, BASE_H / 2), 1.5)


LEGS = [(sx * (D / 2 - 4), sy * (W / 2 - 4)) for sx in (-1, 1) for sy in (-1, 1)]


def sdf_legs(p):
    return min(lathe_z(p, cx, cy, 0, LEG_PROFILE) for cx, cy in LEGS)


def fluff(h):
    a, b = FLUFF_LEVEL
    lv = a + intensity(h) * b
    if h.part == 'back' and h.p[0] > back_x + 2 and _nearest_button(h.p[1], h.p[2]) < 1.1:
        return 'FLUFF', 0.6, 0  # 拉扣
    return 'FLUFF', lv, 0.4


def linen(h):
    a, b = LINEN_LEVEL
    return 'LINEN', a + intensity(h) * b, 0.0


def wood(h):
    a, b = WOOD_LEVEL
    return 'WOOD', a + intensity(h) * b, 0.6


# ---- 毛毯：鼠尾草绿格子毯，搭在左扶手上，从外侧垂下来 ----
BLANKET_X = (-5, 12)      # 沿扶手方向覆盖的范围
BLANKET_T = 0.9           # 厚度的一半
BLANKET_DROP = 11         # 垂到离地多高
BLANKET_PLAID = 7         # 格子间距
blanket_yc = W / 2 - ARM_T / 2
blanket_zc = z_base + ARM_H + 1
blanket_r = ROLL_R + 1.1
blanket_y_out = blanket_yc + blanket_r       # 垂下部分贴着的平面


def sdf_blanket(p):
    x, y, z = p
    # 包着扶手卷的那一圈（只要上半圈和外侧）
    dy, dz = y - blanket_yc, z - blanket_zc
    shell = abs(math.hypot(dy, dz) - blanket_r) - BLANKET_T
    if dz < -1 and dy < 0:
        shell = max(shell, -dz - 1)
    # 外侧垂下来的部分
    drop = max(abs(y - blanket_y_out) - BLANKET_T, BLANKET_DROP + 2 - z, z - blanket_zc)
    d = min(shell, drop)
    # 底边流苏
    xr = (x - BLANKET_X[0]) % 2 - 1
    fringe = max(abs(xr) - 0.45, abs(y - blanket_y_out) - 0.5, BLANKET_DROP - z, z - BLANKET_DROP - 2.5)
    d = min(d, fringe)
    x0, x1 = BLANKET_X
    return max(d, abs(x - (x0 + x1) / 2) - (x1 - x0) / 2)


def blanket(h):
    x, y, z = h.p
    lv = 1.0 + intensity(h) * 4.6
    if z < BLANKET_DROP + 2:  # 流苏
        return 'SAGE', lv - 0.6, 0.3
    s = z if y > blanket_yc + 1 else blanket_zc + 6 + (blanket_yc + 1 - y)  # 沿毯子往下的坐标
    bx = (x - BLANKET_X[0]) % BLANKET_PLAID < 1.5
    bs = s % BLANKET_PLAID < 1.5
    if bx and bs:
        lv += 1.6
    elif bx or bs:
        lv += 0.9
    return 'SAGE', lv, 0.3


@functools.lru_cache(maxsize=None)
def scene(with_blanket=True):
    """渲染沙发。faye.py 也要用（坐进沙发时，靠近观众的扶手要挡住她），所以缓存起来。"""
    hw, hd = W / 2, D / 2
    pad = FUZZ + 1
    roll_z = z_base + ARM_H + 1
    parts = [
        Part('legs', wood, sdf=sdf_legs, aabb=((-hd, -hw, 0), (hd, hw, LEG_H + 0.5)), outline=(0, 2)),
        Part('base', linen, sdf=sdf_base, aabb=((-hd, -hw, z_base), (hd, hw, z_seat)), outline=(0, 2)),
        Part('back', fluff, sdf=fuzzy(sdf_back), smooth=sdf_back,
             aabb=((-hd - pad, -hw - pad, z_seat - pad), (-hd + BACK_T + pad + 2, hw + pad, z_seat + BACK_H + pad)),
             outline=(1, 3), tex=0.6),
        Part('seat', fluff, sdf=fuzzy(sdf_seat), smooth=sdf_seat,
             aabb=((-hd, -hw + ARM_T - 2, z_seat - pad), (hd + pad, hw - ARM_T + 2, z_seat + SEAT_H + 2 + pad)),
             outline=(1, 3), tex=0.6),
    ]
    if with_blanket:
        parts.append(Part('blanket', blanket, sdf=sdf_blanket,
             aabb=((BLANKET_X[0], blanket_yc - blanket_r - 1, BLANKET_DROP - 0.5),
                   (BLANKET_X[1], blanket_y_out + 1.5, blanket_zc + blanket_r + 1.5)),
             outline=(0, 2)))
    for side, name in ((1, 'left'), (-1, 'right')):
        y0, y1 = sorted((side * (hw - ARM_T), side * hw))
        parts.append(Part(f'arm_{name}', linen, sdf=sdf_arm(side),
                          aabb=((-hd, y0, z_base), (hd, y1, z_base + ARM_H)), outline=(0, 2)))
        roll = sdf_roll(side)
        parts.append(Part(f'roll_{name}', fluff, sdf=fuzzy(roll), smooth=roll,
                          aabb=((-hd - pad, y0 - ROLL_R + ARM_T / 2 - pad - 1, roll_z - ROLL_R - pad),
                                (hd + pad, y1 + ROLL_R - ARM_T / 2 + pad + 1, roll_z + ROLL_R + pad)),
                          outline=(1, 3), tex=0.6))
    return render(parts, margin=2, seed=SEED,
                  floor_shadow=dict(alpha=120, ao=6.0, ao_strength=0.9, cast=0.55, pad=8))


def build():
    # 毛毯单独一层：Faye 盖着毯子睡觉时，扶手上的毯子要藏起来
    full, bare = scene(True), scene(False)
    out = from_result('armchair', bare)
    out[1].img = full.shadow   # 投影还按带毯子算（两次渲染的范围一样）
    (blanket_img,), anchor = cutout([full], 'blanket')
    out.append(Sprite('armchair_blanket', blanket_img, anchor, z_bias=2, meta={'hideWhen': 'sleep'}))
    return out
