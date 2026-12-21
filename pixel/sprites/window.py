"""左墙上的窗户：木窗框 + 窗台，以及窗外天空的 6 个变体（白天 / 黄昏 / 夜晚 × 晴 / 阴）。

本地坐标：原点在左墙面（x=0）上、窗户中线的地面处，y 沿墙，z 向上。
输出三层，从下到上：window_sky（窗外）、前端的雨雪粒子、window（窗框和玻璃反光）。
"""

import math

from lib import iso, palette
from lib.render import Part, render
from lib.shade import dither, intensity
from lib.shape import hash01, noise3
from lib.sprite import Sprite, paint

# ---- 可调参数 ----
HALF_W = 26               # 玻璃半宽（沿 y）
Z0, Z1 = 64, 138          # 玻璃上下沿
TRIM = 3                  # 窗框宽
MULLION_Z = 106           # 横档高度
HORIZON = 84              # 远山的大致高度
SEED = 23

TIMES = ('day', 'dusk', 'night')
WEATHERS = ('clear', 'overcast')


def _frame(h):
    lv = 1.2 + intensity(h) * 4.8
    if h.n[2] > 0.5:
        lv += 0.4
    return 'WOOD', lv, 0.3


def _glass(h):
    _, y, z = h.p
    s = (z + y * 0.9) % 46
    if s < 4 or 8 < s < 9.5:  # 两道斜的反光
        return 'GLASS', 6, 0, 46
    return (None,)


def _parts():
    t = TRIM
    box = lambda name, lo, hi, mat=_frame: Part(name, mat, box=(lo, hi), outline=(0, 2), shadow=False)
    return [
        box('glass', (-1, -HALF_W, Z0), (0.2, HALF_W, Z1), _glass),
        box('trim_l', (0, -HALF_W - t, Z0 - 2), (2, -HALF_W, Z1 + t)),
        box('trim_r', (0, HALF_W, Z0 - 2), (2, HALF_W + t, Z1 + t)),
        box('trim_t', (0, -HALF_W - t, Z1), (2, HALF_W + t, Z1 + t)),
        box('sill', (0, -HALF_W - t - 2, Z0 - 4), (5, HALF_W + t + 2, Z0 - 1)),
        box('apron', (0, -HALF_W - 1, Z0 - 8), (1.5, HALF_W + 1, Z0 - 4)),
        box('mullion_v', (0, -0.8, Z0), (1.2, 0.8, Z1)),
        box('mullion_h', (0, -HALF_W, MULLION_Z), (1.2, HALF_W, MULLION_Z + 1.6)),
    ]


# ---- 窗外 ----

def _hill(y):
    return HORIZON + 6 * math.sin(y * 0.07 + 1.3) + 4 * noise3(y * 0.12, 0, 0, SEED)


def _trees(y):
    return HORIZON - 9 + 8 * noise3(y * 0.45, 3, 0, SEED) + 3 * noise3(y * 1.1, 5, 0, SEED)


def _sky(time, weather, y, z, i, j):
    t = (z - Z0) / (Z1 - Z0)  # 0 在下沿，1 在上沿
    overcast = weather == 'overcast'

    # 远处的小房子，夜里窗户亮着
    if -2 <= y <= 9 and z <= HORIZON - 4 + (3 - abs(y - 3.5)) * 0.9:
        house = z <= HORIZON - 7 or abs(y - 3.5) * 0.9 + (z - (HORIZON - 7)) <= 4.5
        if house:
            if time != 'day' and HORIZON - 12 < z < HORIZON - 9 and (0 < y < 2 or 5 < y < 7):
                return palette.pick('FIRE', 5)
            lv = {'day': 2.4, 'dusk': 1.2, 'night': 0.4}[time]
            return palette.pick('HILL', dither(lv, i, j))
    if z <= _trees(y):
        lv = {'day': 2.2, 'dusk': 1.0, 'night': 0.3}[time] - (0.4 if overcast else 0)
        return palette.pick('HILL', dither(lv, i, j))
    if z <= _hill(y):
        lv = {'day': 4.2, 'dusk': 2.2, 'night': 1.1}[time] - (0.8 if overcast else 0)
        return palette.pick('HILL', dither(lv + (z - HORIZON) * 0.05, i, j))

    if overcast:
        lo, hi = {'day': (6.0, 3.6), 'dusk': (3.8, 2.0), 'night': (1.8, 0.4)}[time]
        lv = lo + (hi - lo) * t + (noise3(y * 0.12, z * 0.3, 1, SEED) - 0.5) * 1.2
        if time == 'dusk' and t < 0.25:
            return palette.pick('SKY_DUSK', dither(3.2 - t * 6, i, j, 0.8))
        return palette.pick('GRAY', dither(lv, i, j))

    if time == 'night':
        if (y + 13) ** 2 + (z - 124) ** 2 < 12:  # 月亮
            return palette.pick('SKY_DAY', 6 if (y + 12) ** 2 + (z - 125) ** 2 < 6 else 5)
        if hash01(int(y), int(z), 9, SEED) > 0.985 and z > HORIZON + 8:
            return palette.pick('SKY_NIGHT', 6)
        return palette.pick('SKY_NIGHT', dither(4.4 - t * 4.2, i, j))
    if time == 'dusk':
        return palette.pick('SKY_DUSK', dither(6.4 - t * 6.0, i, j))
    cloud = noise3(y * 0.11, z * 0.32, 2, SEED) + noise3(y * 0.25, z * 0.6, 4, SEED) * 0.4
    if z > 100 and cloud > 1.02:
        return palette.pick('SKY_DAY', 6 if cloud > 1.12 else 5)
    return palette.pick('SKY_DAY', dither(4.8 - t * 3.6, i, j))


def _corners():
    return [iso.to_screen(0, y, z) for y, z in ((-HALF_W, Z1), (HALF_W, Z1), (HALF_W, Z0), (-HALF_W, Z0))]


def build():
    res = render(_parts(), margin=1)

    pts = _corners()
    umin = math.floor(min(p[0] for p in pts))
    vmin = math.floor(min(p[1] for p in pts))
    w = math.ceil(max(p[0] for p in pts)) - umin
    h = math.ceil(max(p[1] for p in pts)) - vmin

    def variant(time, weather):
        def px(u, v, i, j):
            y, z = iso.left_wall_point(u, v, 0)
            if not (-HALF_W <= y <= HALF_W and Z0 <= z <= Z1):
                return None
            return _sky(time, weather, y, z, i, j) + (255,)
        return paint(umin, vmin, w, h, px)

    variants = {f'{t}-{wt}': variant(t, wt) for t in TIMES for wt in WEATHERS}
    sky = Sprite('window_sky', variants=variants, anchor=(-umin, -vmin), layer='wall')
    center = iso.to_screen(0, 0, (Z0 + Z1) / 2)
    frame = Sprite('window', res.img, res.anchor, layer='wall', z_bias=2,
                   meta={'points': {'glass': pts, 'light': [center]}})
    return [sky, frame]
