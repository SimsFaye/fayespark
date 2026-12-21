"""程序生成的小风景，给照片墙当样例照片、填充照片和明信片用。

scene(kind, w, h, seed) 画一张 w×h 的图，坐标按比例算，所以 7×7 和 96×96 画的是同一个构图。
真照片由 photos.py 处理成像素版之后放进 pixel/photos/，会替代这里的样例。
"""

import math

from .palette import pick
from .png import Image
from .shade import dither
from .shape import hash01, noise3

KINDS = ('sea_dusk', 'mountains', 'forest', 'night_town', 'field', 'snow', 'beach', 'flowers')


def _ridge(fx, base, amp, freq, seed, k=0):
    """一条起伏的山脊线，返回 0..1 的高度（从上往下量）。"""
    return base + amp * (noise3(fx * freq, k * 3.1, 0.5, seed) - 0.5) + amp * 0.35 * (noise3(fx * freq * 3, k, 2, seed) - 0.5)


def _sky(ramp, top, bottom, fy, hor, i, j):
    t = min(1.0, fy / hor) if hor > 0 else 1.0
    return pick(ramp, dither(top + (bottom - top) * t, i, j))


def _px(kind, fx, fy, i, j, w, h, seed):
    s = seed
    if kind == 'sea_dusk':
        hor = 0.56 + (hash01(s, 1, 0, 7) - 0.5) * 0.1
        sx = 0.3 + hash01(s, 2, 0, 7) * 0.4
        if fy < hor:
            if (fx - sx) ** 2 + ((fy - hor + 0.12) * 1.0) ** 2 < 0.011:
                return pick('SKY_DUSK', 6)
            return _sky('SKY_DUSK', 1.4, 6.2, fy, hor, i, j)
        d = fy - hor
        if abs(fx - sx) < 0.05 + d * 0.5 and (j + int(fx * 7)) % 3 == 0:
            return pick('SKY_DUSK', 5)
        return pick('SKY_NIGHT', dither(4.6 - d * 6, i, j))
    if kind == 'mountains':
        far = _ridge(fx, 0.42, 0.34, 2.2, s, 1)
        near = _ridge(fx, 0.62, 0.22, 3.0, s, 2)
        lake = 0.8
        if fy > lake:
            return pick('SKY_DAY', dither(2.4 - (fy - lake) * 4, i, j))
        if fy > near:
            return pick('HILL', dither(2.6 - (fy - near) * 3, i, j))
        if fy > far:
            snow = fy < far + 0.07 and far < 0.4
            return pick('FLUFF', 6) if snow else pick('HILL', dither(4.4, i, j))
        return _sky('SKY_DAY', 2.0, 5.6, fy, far, i, j)
    if kind == 'forest':
        tree = 0.32 + 0.3 * abs(math.sin(fx * 21 + s)) * (0.6 + 0.4 * noise3(fx * 9, 0, 0, s))
        if fy > 0.82:
            return pick('LEAF', dither(3.4, i, j))
        if fy > tree:
            return pick('LEAF', dither(1.4 + (fy - tree) * 1.5 + noise3(fx * 30, fy * 30, 0, s) * 0.8, i, j))
        return _sky('SKY_DAY', 3.0, 6.0, fy, tree, i, j)
    if kind == 'night_town':
        col = math.floor(fx * 6 + hash01(s, 3, 0, 7))
        roof = 0.5 + hash01(col, s, 1, 7) * 0.22
        if fy > roof:
            lit = hash01(math.floor(fx * 18), math.floor(fy * 14), s, 7) > 0.72
            return pick('FIRE', 5) if lit and fy > roof + 0.05 else pick('GRAY', 1)
        if (fx - 0.78) ** 2 + (fy - 0.18) ** 2 < 0.006:
            return pick('SKY_DAY', 6)
        if hash01(i, j, s, 5) > 0.97:
            return pick('SKY_NIGHT', 6)
        return _sky('SKY_NIGHT', 1.0, 4.0, fy, roof, i, j)
    if kind == 'field':
        hor = 0.42
        if fy < hor:
            cloud = noise3(fx * 4, fy * 7, 1, s) > 0.68
            return pick('SKY_DAY', 6) if cloud else _sky('SKY_DAY', 2.6, 5.4, fy, hor, i, j)
        band = math.floor((fy - hor) * 9 + fx * 1.4)
        ramp = ('SAGE', 'OAK', 'LEAF', 'OAK')[band % 4]
        return pick(ramp, dither(4.6 - (band % 2) * 0.8, i, j))
    if kind == 'snow':
        hill = _ridge(fx, 0.5, 0.18, 2.0, s, 3)
        if fy > hill:
            trunk = abs(math.sin(fx * 13 + s)) < 0.12 and fy < hill + 0.22
            return pick('LEAF', 1) if trunk else pick('FLUFF', dither(5.6 - (fy - hill) * 1.5, i, j))
        return _sky('GRAY', 4.0, 6.0, fy, hill, i, j)
    if kind == 'beach':
        sea, sand = 0.5, 0.72 + 0.05 * math.sin(fx * 8 + s)
        if fy < sea:
            return _sky('SKY_DAY', 3.0, 6.0, fy, sea, i, j)
        if fy < sand - 0.03:
            return pick('SKY_DAY', dither(1.6 + (fy - sea) * 4, i, j))
        if fy < sand:
            return pick('FLUFF', 6)
        return pick('LINEN', dither(5.4 - (fy - sand) * 3, i, j))
    if kind == 'flowers':
        cx = math.floor(fx * 5)
        cy = math.floor(fy * 5)
        ox = hash01(cx, cy, s, 2) * 0.12
        oy = hash01(cx, cy, s, 3) * 0.12
        dx, dy = fx * 5 - cx - 0.5 - ox, fy * 5 - cy - 0.5 - oy
        r = dx * dx + dy * dy
        if fy > 0.2 and r < 0.03:
            return pick('CREAM', 6)
        if fy > 0.2 and r < 0.13:
            return pick('ROSE', 5 if dy < 0 else 4)
        if fy < 0.2:
            return _sky('SKY_DAY', 4.0, 5.6, fy, 0.2, i, j)
        return pick('LEAF', dither(2.2 + noise3(fx * 6, fy * 6, 4, s) * 1.6, i, j))
    raise ValueError(f'unknown scene kind {kind!r}; known: {", ".join(KINDS)}')


def scene(kind, w, h, seed=0):
    img = Image(w, h)
    for j in range(h):
        for i in range(w):
            img.px[j][i] = _px(kind, (i + 0.5) / w, (j + 0.5) / h, i, j, w, h, seed) + (255,)
    return img
