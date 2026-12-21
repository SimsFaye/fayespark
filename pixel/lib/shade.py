"""光照、Bayer 抖动和羊羔绒纹理。

主光方向：壁炉在右墙，所以主光从右墙一侧（-y）斜上方打过来，
在屏幕上表现为右上方来光：顶面最亮，朝右前的面（+x）次之，朝左前的面（+y）最暗。
"""

import math
import random

_L = (0.45, -0.55, 0.70)
_n = math.sqrt(sum(c * c for c in _L))
LIGHT = tuple(c / _n for c in _L)

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def bayer(x, y):
    """[-0.5, 0.5) 的有序抖动阈值。"""
    return (BAYER[y & 3][x & 3] + 0.5) / 16 - 0.5


def dither(level, x, y, amp=1.0):
    return int(math.floor(level + 0.5 + bayer(x, y) * amp))


def lambert(n, light=LIGHT, wrap=0.35):
    d = n[0] * light[0] + n[1] * light[1] + n[2] * light[2]
    return max(0.0, (d + wrap) / (1 + wrap))


def intensity(hit, amb=0.14, key=0.7, fill=0.16):
    """0..1 左右的受光强度：环境光 + 主光（含投影）+ 少量正面补光，再乘环境光遮蔽。"""
    n = hit.n
    front = (n[0] + n[1] + n[2]) * 0.57735
    ao = hit.ao
    return (amb + fill * max(0.0, front)) * ao + key * hit.diffuse * hit.shadow * (0.55 + 0.45 * ao)


def boucle(w, h, seed):
    """羊羔绒小卷的屏幕空间纹理：返回 {(x, y): -1|0|1} 亮度偏移。沿用沙发试验的做法。"""
    rnd = random.Random(seed)
    tex = {}
    for y in range(h):
        for x in range(w):
            if (x + y * 3) % 3:
                continue
            r = rnd.random()
            jx, jy = x + rnd.randint(0, 1), y + rnd.randint(0, 1)
            if r < .42:
                pts = (((jx, jy), 1), ((jx + 1, jy), 1), ((jx - 1, jy + 1), -1),
                       ((jx, jy + 1), 0), ((jx + 1, jy + 1), -1), ((jx + 2, jy), -1))
            elif r < .62:
                pts = (((jx, jy), 1), ((jx, jy + 1), -1), ((jx + 1, jy + 1), -1))
            else:
                continue
            for q, v in pts:
                tex[q] = tex.get(q, 0) + v
    return {q: max(-1, min(1, v)) for q, v in tex.items()}
