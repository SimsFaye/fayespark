"""饮料推车：两层木推车，上层一台小咖啡机、一把茶壶、一个带龙头的柠檬水玻璃罐，下层咖啡豆罐、茶叶罐和一碗柠檬。

点推车选一杯，推车上播一遍冲泡动画，然后那杯出现在茶几上（茶几上的杯子见 cups.py）。
四种饮料的杯子和液体写在这里，cups.py 也用。

本地坐标：原点在推车底面中心，x 是进深，y 是长边，z 向上。

输出的层：
- cart（+ 地面投影）：推车和上面的东西，点了打开饮料菜单
- brew_<饮料>：冲泡动画，sprite sheet 第 0 帧是空杯，后面是倒进去、满了；平时隐藏
"""

import math

from lib import iso, palette
from lib.render import Part, render
from lib.shade import intensity
from lib.shape import capsule, cylinder_z, hash01, lathe_z, round_box
from lib.sprite import Sprite, cutout, sheet

# ---- 可调参数 ----
D = 18            # 进深（沿 x），约 31 厘米
W = 34            # 长（沿 y），约 59 厘米
TOP_Z = 37        # 上层托盘底面，约 65 厘米
LOW_Z = 10        # 下层托盘底面
T = 1.5           # 托盘厚
RAIL = 1.5        # 托盘一圈围边的高度
LEG_R = 0.9
WHEEL_R = 1.5
BREW_FRAMES = 8
BREW_MS = 200
SEED = 81

top = TOP_Z + T       # 上层托盘表面
low = LOW_Z + T       # 下层托盘表面
x0, x1 = -D / 2, D / 2
y0, y1 = -W / 2, W / 2

# 液体颜色：(色阶, 亮度)
COFFEE = ('WOOD', 1.0)
MILK = ('LINEN', 6.0)
LATTE = ('OAK', 4.6)
FOAM = ('LINEN', 5.4)
TEA = ('LEAF', 5.3)
LEMONADE = ('LANTERN', 5.0)
MULLED_WINE = ('PINK', 1.7)
STEAM = palette.pick('LINEN', 6)

# 杯子：r 半径，h 高，saucer 碟子比杯子宽多少
CUPS = {
    'mug': dict(r=2.2, h=4.2, ramp='CLAY', lv=1.8, handle=True),
    'cup': dict(r=2.6, h=3.0, ramp='LINEN', lv=3.6, handle=True, saucer=1.4),
    'teacup': dict(r=2.2, h=2.6, ramp='SAGE', lv=3.2),
    'glass': dict(r=1.8, h=6.0, glass=True),
    'mulled': dict(r=2.1, h=4.6, glass=True, handle=True),
}

# 饮料：杯子、从哪儿倒（推车上的东西）、倒的顺序 [(倒到满杯的几成, 倒出来的颜色, 杯里的颜色)]
DRINKS = {
    'coffee': dict(cup='mug', source='machine', hot=True, pour=[(1.0, COFFEE, COFFEE)]),
    'latte': dict(cup='cup', source='machine', hot=True, pour=[(0.45, COFFEE, COFFEE), (1.0, MILK, LATTE)], foam=True),
    'tea': dict(cup='teacup', source='teapot', hot=True, pour=[(1.0, TEA, TEA)]),
    'lemonade': dict(cup='glass', source='dispenser', hot=False, pour=[(1.0, LEMONADE, LEMONADE)], straw=True),
    'mulled_wine': dict(cup='mulled', source='mulled', hot=True, pour=[(1.0, MULLED_WINE, MULLED_WINE)], spice=True),
}
FULL = 0.8        # 倒到杯子内部深度的多少

# 推车上层每样东西倒出来的地方（出水口）和杯子放的位置 (x, y, 杯底 z)
SOURCES = {
    'machine': dict(spout=(3.2, -9.0, top + 7.6), cup=(3.2, -9.0, top + 0.8)),
    'teapot': dict(spout=(3.9, 2.0, top + 5.0), cup=(4.4, 2.0, top)),
    'dispenser': dict(spout=(1.8, 11.5, top + 6.8), cup=(1.9, 11.5, top)),
    'mulled': dict(spout=(4.6, 6.8, top + 7.8), cup=(4.6, 6.8, top)),
}


# ---- 杯子和饮料（cups.py 也用） ----

def cup_parts(drink, cx, cy, z0, fill, prefix, stream_from=None, done=False):
    """一杯饮料的零件。fill 是满杯的几成（0..1），stream_from 给出水口时画一道倒下去的水流，
    done 时加上拉花 / 吸管。返回 (零件, 液面中心, 液体底部中心)，后两个是世界坐标。"""
    d = DRINKS[drink]
    c = CUPS[d['cup']]
    r, h = c['r'], c['h']
    if c.get('saucer'):
        sr = r + c['saucer']
        parts = [Part(prefix + 'saucer', lambda hit: (c['ramp'], c['lv'] + intensity(hit) * 2.6, 0.3),
                      sdf=lambda p: cylinder_z(p, cx, cy, z0, z0 + 0.6, sr),
                      aabb=((cx - sr, cy - sr, z0), (cx + sr, cy + sr, z0 + 0.6)), outline=(1, 4))]
        z0 += 0.6
    else:
        parts = []
    z1 = z0 + h
    wall = 0.5
    zin = z0 + (0.8 if c.get('glass') else 0.6)
    surface = zin + (z1 - zin) * FULL * fill

    # 现在杯里是什么颜色、倒的是什么
    pour_color, liquid = d['pour'][0][1], d['pour'][0][2]
    for upto, pc, lc in d['pour']:
        pour_color, liquid = pc, lc
        if fill <= upto + 1e-6:
            break

    def shell(p):
        return max(cylinder_z(p, cx, cy, z0, z1, r), -cylinder_z(p, cx, cy, zin, z1 + 1, r - wall))

    if c.get('glass'):
        def glass(hit):
            if hit.p[2] < surface - 0.2 and fill > 0 and hit.n[2] < 0.5:
                return liquid[0], liquid[1] - 0.8 + intensity(hit) * 1.4, 0.4
            return 'GLASS', 0, 0, 110
        parts.append(Part(prefix + 'glass', glass, sdf=shell, aabb=((cx - r, cy - r, z0), (cx + r, cy + r, z1)),
                          outline=None, shadow=False))
        if c.get('handle'):
            dx, dy = math.sqrt(0.5), -math.sqrt(0.5)
            a = (cx + dx * (r - 0.1), cy + dy * (r - 0.1), z1 - 0.9)
            b = (cx + dx * (r + 1.1), cy + dy * (r + 1.1), z1 - 1.1)
            e = (cx + dx * (r + 1.1), cy + dy * (r + 1.1), z0 + 1.0)
            f = (cx + dx * (r - 0.1), cy + dy * (r - 0.1), z0 + 0.9)
            parts.append(Part(prefix + 'handle', lambda hit: ('GLASS', 0, 0, 145),
                              sdf=lambda p: min(capsule(p, a, b, 0.42), capsule(p, b, e, 0.42), capsule(p, e, f, 0.42)),
                              aabb=((cx - 1, cy - r - 2.5, z0), (cx + r + 2.5, cy + 1, z1)),
                              outline=None, shadow=False))
    else:
        ramp, lv = c['ramp'], c['lv']

        def ceramic(hit):
            if hit.n[2] > 0.5 and hit.p[2] > z1 - 0.4:
                return ramp, lv + 2.0, 0  # 杯口
            return ramp, lv + intensity(hit) * 3.0, 0.3
        parts.append(Part(prefix + 'body', ceramic, sdf=shell, aabb=((cx - r, cy - r, z0), (cx + r, cy + r, z1)),
                          outline=(0, 4)))
        if c.get('handle'):
            dx, dy = math.sqrt(0.5), -math.sqrt(0.5)  # 把手朝屏幕右边
            a = (cx + dx * (r - 0.2), cy + dy * (r - 0.2), z1 - 0.8)
            b = (cx + dx * (r + 1.2), cy + dy * (r + 1.2), z1 - 1.1)
            e = (cx + dx * (r + 1.2), cy + dy * (r + 1.2), z0 + 1.0)
            f = (cx + dx * (r - 0.2), cy + dy * (r - 0.2), z0 + 0.9)
            parts.append(Part(prefix + 'handle', ceramic,
                              sdf=lambda p: min(capsule(p, a, b, 0.45), capsule(p, b, e, 0.45), capsule(p, e, f, 0.45)),
                              aabb=((cx - 1, cy - r - 2.5, z0), (cx + r + 2.5, cy + 1, z1)), outline=(0, 4)))

    if fill > 0:
        foam = done and d.get('foam')

        def drink_mat(hit):
            if foam:
                if math.hypot(hit.p[0] - cx, hit.p[1] - cy) < 0.9:
                    return LATTE[0], LATTE[1] - 0.4, 0  # 拉花中间一点
                return FOAM[0], FOAM[1], 0.4
            return liquid[0], liquid[1] + 0.3, 0.3
        ri = r - wall - 0.05
        parts.append(Part(prefix + 'liquid', drink_mat, sdf=lambda p: cylinder_z(p, cx, cy, zin, surface, ri),
                          aabb=((cx - ri, cy - ri, zin), (cx + ri, cy + ri, surface)), outline=None, shadow=False))

    if stream_from:
        sx, sy, sz = stream_from
        parts.append(Part(prefix + 'stream', lambda hit: (pour_color[0], pour_color[1] + 0.4, 0),
                          sdf=lambda p: capsule(p, (sx, sy, sz), (sx, sy, surface), 0.45),
                          aabb=((sx - 0.5, sy - 0.5, surface - 0.5), (sx + 0.5, sy + 0.5, sz + 0.5)),
                          outline=None, shadow=False))

    if done and d.get('straw'):
        a = (cx - 0.4, cy + 0.4, zin + 0.5)
        b = (cx + 1.0, cy - 1.0, z1 + 2.6)
        parts.append(Part(prefix + 'straw', lambda hit: ('ROSE', 3.8 + intensity(hit) * 2, 0),
                          sdf=lambda p: capsule(p, a, b, 0.45),
                          aabb=((cx - 1, cy - 1.5, zin), (cx + 1.5, cy + 1, z1 + 3.1)), outline=(1, 4)))
    if done and d.get('spice'):
        # 肉桂棒 + 一片橙子挂在杯口
        a = (cx - 0.3, cy + 0.3, zin + 1.0)
        b = (cx + 1.1, cy - 0.9, z1 + 2.2)
        parts.append(Part(prefix + 'cinnamon', lambda hit: ('WOOD', 2.6 + intensity(hit) * 2.4, 0.3),
                          sdf=lambda p: capsule(p, a, b, 0.42),
                          aabb=((cx - 1, cy - 1.5, zin), (cx + 1.6, cy + 1, z1 + 2.7)), outline=(0, 3)))
        ox, oy, oz = cx - 0.9, cy + 0.9, z1 + 0.2
        parts.append(Part(prefix + 'orange', lambda hit: ('FIRE', 3.8 + intensity(hit) * 1.4, 0.2),
                          sdf=lambda p: math.dist(p, (ox, oy, oz)) - 0.85,
                          aabb=((ox - 1, oy - 1, oz - 1), (ox + 1, oy + 1, oz + 1)), outline=(0, 3)))
    return parts, (cx, cy, surface), (cx, cy, zin)


def steam_pixels(su, sv, k, n=2):
    """热气：几缕从液面升起、左右飘的小像素。返回 [(u, v, alpha)]，u、v 是屏幕坐标。"""
    out = []
    for w in range(n):
        for m in range(2):
            hgt = (k * 1.5 + w * 4 + m * 5) % 10
            u = su + (w * 2 - 1) * 0.8 + math.sin(hgt / 2.2 + w * 2) * 1.2
            out.append((math.floor(u), math.floor(sv - 2 - hgt), int(180 * (1 - hgt / 10))))
    return out


# ---- 推车 ----

def _wood(hit):
    lv = 1.4 + intensity(hit) * 4.6
    if hit.n[2] > 0.5:
        lv += 0.4
    return 'WOOD', lv, 0.4 if hit.n[2] > 0.5 else 0


def _box(name, lo, hi, mat=_wood, outline=(0, 3), r=0.3):
    c = tuple((a + b) / 2 for a, b in zip(lo, hi))
    hh = tuple((b - a) / 2 for a, b in zip(lo, hi))
    return Part(name, mat, sdf=lambda p: round_box(p, c, hh, r), aabb=(lo, hi), outline=outline)


def _tray(name, z):
    s = z + T
    return [
        _box(name, (x0, y0, z), (x1, y1, s)),
        _box(name + '_rail_f', (x1 - 0.8, y0, s), (x1, y1, s + RAIL)),
        _box(name + '_rail_b', (x0, y0, s), (x0 + 0.8, y1, s + RAIL)),
        _box(name + '_rail_l', (x0, y1 - 0.8, s), (x1, y1, s + RAIL)),
        _box(name + '_rail_r', (x0, y0, s), (x1, y0 + 0.8, s + RAIL)),
    ]


def _frame():
    parts = _tray('top', TOP_Z) + _tray('low', LOW_Z)
    for k, (lx, ly) in enumerate(((x0 + 1, y0 + 1), (x0 + 1, y1 - 1), (x1 - 1, y0 + 1), (x1 - 1, y1 - 1))):
        parts.append(Part(f'leg{k}', _wood, sdf=lambda p, lx=lx, ly=ly: cylinder_z(p, lx, ly, WHEEL_R * 1.6, top + RAIL, LEG_R),
                          aabb=((lx - 1, ly - 1, WHEEL_R), (lx + 1, ly + 1, top + RAIL)), outline=(0, 3)))
        parts.append(Part(f'wheel{k}', lambda hit: ('SOOT', 2.0 + intensity(hit) * 3.5, 0),
                          sdf=lambda p, lx=lx, ly=ly: math.dist(p, (lx, ly, WHEEL_R)) - WHEEL_R,
                          aabb=((lx - 2, ly - 2, 0), (lx + 2, ly + 2, 2 * WHEEL_R)), outline=(0, 2)))
    # 一头的推手
    hz = top + 6
    a, b = (x0 + 1, y0 - 2.2, hz), (x1 - 1, y0 - 2.2, hz)
    parts.append(Part('handle', _wood, sdf=lambda p: min(
        capsule(p, a, b, 0.7),
        capsule(p, (x0 + 1, y0 + 1, top + RAIL), a, 0.6),
        capsule(p, (x1 - 1, y0 + 1, top + RAIL), b, 0.6)),
        aabb=((x0, y0 - 3, top), (x1, y0 + 2, hz + 1)), outline=(0, 3)))
    return parts


def _glass_jar(name, cx, cy, z0, z1, r, fill_z, fill_mat):
    """玻璃罐：fill_z 以下是里面装的东西（不透明），以上是半透明玻璃。"""
    def mat(hit):
        if hit.p[2] < fill_z and hit.n[2] < 0.5:
            return fill_mat(hit)
        return 'GLASS', 0, 0, 110

    def sdf(p):
        return max(cylinder_z(p, cx, cy, z0, z1, r), -cylinder_z(p, cx, cy, z0 + 0.6, z1 + 1, r - 0.5))
    inner = Part(name + '_fill', fill_mat, sdf=lambda p: cylinder_z(p, cx, cy, z0 + 0.6, fill_z, r - 0.55),
                 aabb=((cx - r, cy - r, z0), (cx + r, cy + r, fill_z)), outline=None, shadow=False)
    return [Part(name, mat, sdf=sdf, aabb=((cx - r, cy - r, z0), (cx + r, cy + r, z1)), outline=None, shadow=False),
            inner]


def _lemonade(hit):
    x, y, z = hit.p
    lv = LEMONADE[1] - 0.6 + intensity(hit) * 1.4
    if hash01(math.floor(y * 0.7), math.floor(z * 0.7), 0, SEED) > 0.82:
        return 'LANTERN', 6, 0  # 罐里泡着的柠檬片
    return 'LANTERN', lv, 0.4


def _beans(hit):
    x, y, z = hit.p
    return 'WOOD', 1.0 + hash01(math.floor(x * 1.3), math.floor(y * 1.3), math.floor(z * 1.3), SEED) * 2.2, 0


def _machine():
    body = lambda hit: ('LINEN', 2.6 + intensity(hit) * 3.4, 0.3) if hit.n[2] < 0.5 else ('GRAY', 4.0 + intensity(hit) * 2, 0.3)
    metal = lambda hit: ('GRAY', 2.0 + intensity(hit) * 4.5, 0.3)
    return [
        _box('machine', (-7.5, -13, top), (0, -5, top + 12.5), mat=body, outline=(0, 4), r=1.0),
        _box('machine_neck', (-0.5, -10, top + 8.8), (2.6, -8, top + 10.2), mat=metal, outline=(0, 4)),
        Part('machine_group', metal, sdf=lambda p: cylinder_z(p, 3.2, -9, top + 8.2, top + 10, 1.4),
             aabb=((1.7, -10.5, top + 8.1), (4.7, -7.5, top + 10.1)), outline=(0, 4)),
        Part('machine_handle', lambda hit: ('SOOT', 2.0 + intensity(hit) * 3, 0),
             sdf=lambda p: capsule(p, (3.6, -9.6, top + 8.6), (6.6, -12.6, top + 8.4), 0.55),
             aabb=((3, -13.3, top + 7.8), (7.3, -9, top + 9.2)), outline=(0, 2)),
        _box('machine_tray', (0, -12, top), (6.6, -6, top + 0.8), mat=metal, outline=(0, 4), r=0.2),
        Part('machine_dial', lambda hit: ('ROSE', 3 + intensity(hit) * 2.5, 0),
             sdf=lambda p: math.dist(p, (0.1, -6.4, top + 11)) - 0.8,
             aabb=((-0.8, -7.3, top + 10.1), (1, -5.5, top + 11.9)), outline=(0, 3)),
    ]


def _teapot():
    cx, cy = -2.5, 2.0
    glaze = lambda hit: ('SAGE', 2.4 + intensity(hit) * 3.8, 0.3)
    profile = [2.2, 3.0, 3.6, 3.9, 3.9, 3.6, 3.0, 2.2, 1.6]
    return [
        Part('teapot', glaze, sdf=lambda p: lathe_z(p, cx, cy, top, profile),
             aabb=((cx - 4, cy - 4, top), (cx + 4, cy + 4, top + 8)), outline=(0, 4)),
        Part('teapot_knob', glaze, sdf=lambda p: math.dist(p, (cx, cy, top + 8.5)) - 0.9,
             aabb=((cx - 1, cy - 1, top + 7.5), (cx + 1, cy + 1, top + 9.5)), outline=(0, 4)),
        Part('teapot_spout', glaze, sdf=lambda p: capsule(p, (0.6, cy, top + 2.6), (3.7, cy, top + 5.3), 0.65),
             aabb=((0, cy - 1, top + 2), (4.4, cy + 1, top + 6)), outline=(0, 4)),
        Part('teapot_handle', glaze, sdf=lambda p: min(
            capsule(p, (cx, cy + 3.2, top + 6), (cx, cy + 5.4, top + 5.4), 0.55),
            capsule(p, (cx, cy + 5.4, top + 5.4), (cx, cy + 5.4, top + 2.6), 0.55),
            capsule(p, (cx, cy + 5.4, top + 2.6), (cx, cy + 3.4, top + 2), 0.55)),
            aabb=((cx - 1, cy + 2.5, top + 1.4), (cx + 1, cy + 6.1, top + 6.6)), outline=(0, 4)),
    ]


def _dispenser():
    cx, cy = -3.0, 11.5
    metal = lambda hit: ('GRAY', 2.4 + intensity(hit) * 4.5, 0.3)
    return [
        _box('disp_stand', (-6.2, 8.2, top), (0.2, 14.8, top + 6.5)),
        *_glass_jar('disp_jar', cx, cy, top + 6.5, top + 14, 3.1, top + 12, _lemonade),
        Part('disp_lid', _wood, sdf=lambda p: cylinder_z(p, cx, cy, top + 14, top + 15, 2.5),
             aabb=((cx - 2.5, cy - 2.5, top + 14), (cx + 2.5, cy + 2.5, top + 15)), outline=(0, 3)),
        Part('disp_tap', metal, sdf=lambda p: min(capsule(p, (0, cy, top + 8), (1.8, cy, top + 8), 0.6),
                                                 capsule(p, (1.8, cy, top + 8), (1.8, cy, top + 7.2), 0.45)),
             aabb=((-0.6, cy - 0.7, top + 6.7), (2.5, cy + 0.7, top + 8.7)), outline=(0, 4)),
    ]


def _lower():
    bowl = lambda hit: ('LINEN', 3.0 + intensity(hit) * 3.0, 0.3)
    lemon = lambda hit: ('LANTERN', 3.0 + intensity(hit) * 2.8, 0.3)
    parts = [
        *_glass_jar('beans', -3.5, -10, low, low + 6, 2.6, low + 4.6, _beans),
        Part('beans_lid', _wood, sdf=lambda p: cylinder_z(p, -3.5, -10, low + 6, low + 6.8, 2.7),
             aabb=((-6.2, -12.7, low + 6), (-0.8, -7.3, low + 6.8)), outline=(0, 3)),
        Part('tin', lambda hit: ('ROSE', 2.4 + intensity(hit) * 3.4, 0.3) if hit.p[2] < low + 4.2 or hit.n[2] > 0.5
             else ('LINEN', 4.5, 0), sdf=lambda p: cylinder_z(p, -3.5, -2.8, low, low + 5, 2.2),
             aabb=((-5.7, -5, low), (-1.3, -0.6, low + 5)), outline=(0, 4)),
        Part('bowl', bowl, sdf=lambda p: lathe_z(p, -1.5, 6.5, low, [1.8, 2.6, 3.1, 3.3]),
             aabb=((-4.8, 3.2, low), (1.8, 9.8, low + 3)), outline=(0, 4)),
    ]
    for k, (lx, ly, lz) in enumerate(((-2.4, 5.6, 3.4), (-0.4, 7.4, 3.3), (-1.2, 6.0, 4.6))):
        parts.append(Part(f'lemon{k}', lemon, sdf=lambda p, c=(lx, ly, low + lz): math.dist(p, c) - 1.35,
                          aabb=((lx - 1.4, ly - 1.4, low + lz - 1.4), (lx + 1.4, ly + 1.4, low + lz + 1.4)),
                          outline=(0, 4)))
    return parts


def _winter_bottle():
    """冬季推车下层多放一瓶热红酒：深绿玻璃瓶 + 奶油酒标 + 暗红封口。"""
    cx, cy = 2.6, 12.2
    profile = [1.8, 1.9, 1.9, 1.9, 1.9, 1.9, 1.9, 1.75, 1.4, 0.95, 0.72, 0.72, 0.72, 0.82]

    def mat(hit):
        z = hit.p[2] - low
        if 2.4 <= z <= 6.2 and (hit.p[0] > cx - 0.2 or hit.p[1] > cy - 0.2):
            if 3.6 <= z <= 4.3:
                return 'PINK', 1.6 + intensity(hit) * 1.6, 0.2  # 酒标中间一条暗红线
            return 'LINEN', 3.6 + intensity(hit) * 2.4, 0.2
        if z > 11.2:
            return 'PINK', 1.2 + intensity(hit) * 2.0, 0.2  # 瓶口酒封
        return 'LEAF', 0.4 + intensity(hit) * 2.4, 0.3

    return [
        Part('winter_bottle', mat, sdf=lambda p: lathe_z(p, cx, cy, low, profile),
             aabb=((cx - 2.1, cy - 2.1, low), (cx + 2.1, cy + 2.1, low + len(profile))), outline=(0, 3)),
    ]


def _pour_bottle(spout):
    """冲泡热红酒时倾斜在杯口上方倒酒的酒瓶。"""
    sx, sy, sz = spout
    neck = (sx, sy, sz + 0.6)
    shoulder = (sx - 1.8, sy - 1.4, sz + 2.4)
    base = (sx - 5.2, sy - 4.0, sz + 5.6)

    def mat(hit):
        if hit.p[2] < sz + 1.4:
            return 'PINK', 1.4 + intensity(hit) * 1.8, 0.2
        return 'LEAF', 0.6 + intensity(hit) * 2.4, 0.3

    lo = (min(neck[0], base[0]) - 2.2, min(neck[1], base[1]) - 2.2, sz - 0.5)
    hi = (max(neck[0], base[0]) + 2.2, max(neck[1], base[1]) + 2.2, base[2] + 2.2)
    return [
        Part('brew_bottle', mat,
             sdf=lambda p: min(capsule(p, neck, shoulder, 0.72), capsule(p, shoulder, base, 1.65)),
             aabb=(lo, hi), outline=(0, 3)),
    ]


def _top_items():
    return _machine() + _teapot() + _dispenser()


def _brew_frames(drink):
    src = SOURCES[DRINKS[drink]['source']]
    cx, cy, cz = src['cup']
    pouring = BREW_FRAMES - 3
    renders, surfaces = [], []
    for k in range(BREW_FRAMES):
        fill = 0.0 if k == 0 else min(1.0, k / pouring)
        stream = src['spout'] if 0 < k <= pouring else None
        parts, surface, _ = cup_parts(drink, cx, cy, cz, fill, 'brew_', stream_from=stream, done=k == BREW_FRAMES - 1)
        if drink == 'mulled_wine' and stream:
            parts = parts + _pour_bottle(stream)
        renders.append(render(_tray('top', TOP_Z) + _top_items() + parts, margin=1, seed=SEED))
        surfaces.append(iso.to_screen(*surface))
    steam = {}
    if DRINKS[drink]['hot']:
        for k in range(2, BREW_FRAMES):
            steam[k] = steam_pixels(*surfaces[k], k)
    frames, anchor = cutout(renders, 'brew_', extra=[(u, v) for px in steam.values() for u, v, _ in px])
    for k, px in steam.items():
        for u, v, a in px:
            i, j = u + anchor[0], v + anchor[1]
            if frames[k].px[j][i] is None:
                frames[k].px[j][i] = STEAM + (a,)
    return frames, anchor


def build():
    base_parts = _frame() + _top_items() + _lower()
    res = render(base_parts, margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=5.0, ao_strength=0.8, cast=0.4, pad=5))
    out = [Sprite('cart', res.img, res.anchor), Sprite('cart_shadow', res.shadow, res.anchor, layer='shadow')]

    # 冬季酒瓶：借用完整推车做遮挡与投影，裁出酒瓶本身并标上 season='winter'
    bottle_res = render(base_parts + _winter_bottle(), margin=2, seed=SEED)
    bottle_frames, bottle_anchor = cutout([bottle_res], 'winter_bottle')
    out.append(Sprite('cart_winter_bottle', bottle_frames[0], bottle_anchor, z_bias=1, meta={'season': 'winter'}))

    for drink in DRINKS:
        frames, anchor = _brew_frames(drink)
        out.append(Sprite(f'brew_{drink}', sheet(frames), anchor, frames=len(frames), frame_ms=BREW_MS, z_bias=1,
                          meta={'brew': drink}))
    return out
