"""画人物用的二维“假三维”渲染：每个零件是屏幕上的一块形状，自带法线，按右上方来光上色、抖动、描边。

家具用 lib/render.py 的三维距离场；人物太小、太讲究轮廓，直接在屏幕上摆形状更好控制。
坐标：x 向右，y 向下，像素中心在 i + 0.5。法线 (nx, ny, nz)，nz 朝向观众。
"""

import math

from . import palette
from .png import Image
from .shade import bayer

# 右上方偏前的主光，和场景烘焙的方向一致；比家具更偏上，给头发打顶光
LIGHT = (0.45, -0.72, 0.53)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)


def _n(x, y, z):
    d = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / d, y / d, z / d)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---- 形状：f(x, y) 返回 None 或 (法线, 附加坐标 s) ----

def ellipse(cx, cy, rx, ry):
    def f(x, y):
        dx, dy = (x - cx) / rx, (y - cy) / ry
        d = dx * dx + dy * dy
        if d > 1:
            return None
        return _n(dx, dy, math.sqrt(1 - d) + 0.15), (math.atan2(dy, dx), math.sqrt(d))
    return f


def capsule(ax, ay, bx, by, ra, rb=None):
    """两头半径可以不同的胶囊（圆柱状的四肢、发束）。s = (沿长度 0..1, 横截面 -1..1)。"""
    rb = ra if rb is None else rb
    vx, vy = bx - ax, by - ay
    ll = vx * vx + vy * vy

    def f(x, y):
        t = clamp(((x - ax) * vx + (y - ay) * vy) / ll, 0.0, 1.0)
        ox, oy = x - (ax + vx * t), y - (ay + vy * t)
        r = ra + (rb - ra) * t
        d = math.hypot(ox, oy)
        if d > r:
            return None
        q = d / r
        side = 1 if ox * vy - oy * vx > 0 else -1
        return _n(ox / r, oy / r, math.sqrt(max(0.0, 1 - q * q)) + 0.15), (t, side * q)
    return f


def chain(points, radii):
    """一串胶囊连起来的发束。s 的第一项是整条的长度比例。"""
    segs = [capsule(*points[k], *points[k + 1], radii[k], radii[k + 1]) for k in range(len(points) - 1)]
    n = len(segs)

    def f(x, y):
        best = None
        for k, seg in enumerate(segs):
            hit = seg(x, y)
            if hit and (best is None or hit[0][2] > best[0][2]):
                best = (hit[0], ((k + hit[1][0]) / n, hit[1][1]))
        return best
    return f


def union(*shapes):
    def f(x, y):
        best = None
        for s in shapes:
            hit = s(x, y)
            if hit and (best is None or hit[0][2] > best[0][2]):
                best = hit
        return best
    return f


def poly(pts, round_=2.5, origin=None):
    """多边形，靠近边缘的地方法线朝外翻，看起来是鼓的。s = 相对 origin 的角度（画发丝用）。"""
    m = len(pts)
    ox, oy = origin or pts[0]

    def f(x, y):
        inside = False
        best = 1e9
        bx = by = 0.0
        for k in range(m):
            (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % m]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
            vx, vy = x2 - x1, y2 - y1
            t = clamp(((x - x1) * vx + (y - y1) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
            qx, qy = x1 + vx * t, y1 + vy * t
            d = math.hypot(x - qx, y - qy)
            if d < best:
                best, bx, by = d, qx, qy
        if not inside:
            return None
        t = max(0.0, 1 - best / round_)
        dx, dy = (bx - x) / (best or 1), (by - y) / (best or 1)
        return _n(dx * t, dy * t, 1 - t + 0.25), (math.atan2(y - oy, x - ox), best)
    return f


# ---- 画布 ----

class Figure:
    """按顺序叠零件（后画的在前面），最后统一上色和描边。

    材质 mats: {名字: (色阶, 最暗级, 最亮级, 外轮廓级, 内轮廓级, 抖动幅度)}
    内轮廓是压在别的零件上的边。
    part 名里 '.' 前面是组名，同一组的零件之间不描边（比如脸和下巴）。
    """

    def __init__(self, w, h, mats):
        self.w, self.h, self.mats = w, h, mats
        self.cells = {}
        self.order = 0
        self.shaders = {}

    def add(self, part, mat, shape, shader=None):
        self.order += 1
        for j in range(self.h):
            for i in range(self.w):
                hit = shape(i + 0.5, j + 0.5)
                if hit:
                    self.cells[(i, j)] = (part, mat, hit[0], hit[1], self.order)
        if shader:
            self.shaders[part] = shader

    def cut(self, test):
        """挖掉 test(i, j) 为真的格子（比如裙摆的毛边缺口）。"""
        for q in [q for q in self.cells if test(*q)]:
            del self.cells[q]

    def render(self):
        img = Image(self.w, self.h)
        self.levels = {}
        for (i, j), (part, mat, n, s, order) in self.cells.items():
            ramp, lo, hi, line, inner, amp = self.mats[mat]
            near = [self.cells.get((i + di, j + dj)) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            group = part.split('.')[0]
            if any(c is None for c in near):
                lvl = line
            elif any(c[4] < order and c[0].split('.')[0] != group for c in near):
                lvl = inner
            else:
                d = n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]
                b = clamp((d + 0.25) / 1.25, 0.0, 1.0)
                v = lo + (hi - lo) * b
                if part in self.shaders:
                    v = self.shaders[part](i, j, v, n, s)
                lvl = clamp(math.floor(v + 0.5 + bayer(i, j) * amp), lo - 1, 6)
            self.levels[(i, j)] = lvl
            img.px[j][i] = palette.pick(ramp, lvl) + (255,)
        return img

    def part_at(self, i, j):
        c = self.cells.get((i, j))
        return c and c[0]


def stamp(img, grid, x0, y0, colors, only=None):
    """把字符格子印到图上，'.' 跳过。only(i, j) 为假的位置也跳过（图案只印在裙子上）。"""
    for j, row in enumerate(grid):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            if ch == '.' or not (0 <= x < img.w and 0 <= y < img.h):
                continue
            if only and not only(x, y):
                continue
            img.px[y][x] = colors[ch] + (255,)
