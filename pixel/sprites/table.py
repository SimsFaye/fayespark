"""沙发边的圆形小茶几（木质，单柱脚），上面放一支笔和一本笔记本。笔记本是旧博客的入口，单独一层方便点击。
冬季（seasons.ts 的 winter）前端把茶几这几层藏起来，换成 kotatsu.py 的被炉。

本地坐标：原点在茶几底面中心。
"""

import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import box, capsule, lathe_z
from lib.sprite import from_result

# ---- 可调参数 ----
TOP_R = 12
TOP_Z = 27
TOP_T = 2.5
COLUMN = [6.5, 6.0, 4.5, 3.0, 2.2, 2.0, 2.0, 2.4, 2.0, 1.8, 1.8, 1.8, 1.8, 1.8, 1.8, 1.8, 1.8, 1.8, 1.9,
          2.2, 2.6, 2.2, 1.9, 2.0, 2.6, 3.4, 4.2, 4.6]   # 柱脚半径，从下往上
NOTE = (-1.5, 1.5, 6, 4.5, 1.8)   # 笔记本中心 x, y，半长，半宽，厚度
NOTE_AWAY = (-0.5, 1.2, 3, 2.6)   # Faye 出门时留的便签，贴在笔记本封面上：中心 x, y，半长，半宽
SEED = 61

top_z1 = TOP_Z + TOP_T


def sdf_top(p):
    radial = math.hypot(p[0], p[1]) - TOP_R
    vert = abs(p[2] - (TOP_Z + TOP_T / 2)) - TOP_T / 2
    return min(max(radial, vert), 0.0) + math.hypot(max(radial, 0.0), max(vert, 0.0))


def sdf_column(p):
    return lathe_z(p, 0, 0, 0, COLUMN)


def wood(h):
    lv = 1.0 + intensity(h) * 5.0
    if h.n[2] > 0.6 and h.p[2] > TOP_Z:
        lv += 0.3
    return 'WOOD', lv, 0.4


def pen(h):
    return 'SAGE', 1.0 + intensity(h) * 4.0, 0


def pen_part(z0, name='pen'):
    """桌面上那支笔，z0 是桌面高度。被炉（kotatsu.py）也用。"""
    a, b = (4.5, -8, z0 + 0.6), (9.5, -2.5, z0 + 0.6)
    return Part(name, pen, sdf=lambda p: capsule(p, a, b, 0.6),
                aabb=((3.5, -9, z0), (10.5, -1.5, z0 + 1.4)), outline=(0, 1))


def notebook_part(z0, name='notebook', **kw):
    """笔记本，z0 是桌面高度。"""
    cx, cy, hl, hw, t = NOTE

    def note(h):
        x, y, z = h.p
        lv = 0.9 + intensity(h) * 4.8
        if h.n[2] > 0.5:
            if abs(x - (cx + hl - 2.5)) < 0.6:
                return 'SAGE', lv - 1.2, 0  # 松紧带
            return 'ROSE', lv, 0.3
        if z < z0 + t - 0.5 and z > z0 + 0.5 and not (h.n[1] > 0.5 and y < cy):
            return 'LINEN', lv + 0.4, 0  # 书页
        return 'ROSE', lv - 0.6, 0

    return Part(name, note, sdf=lambda p: box(p, (cx, cy, z0 + t / 2), (hl, hw, t / 2)),
                aabb=((cx - hl, cy - hw, z0), (cx + hl, cy + hw, z0 + t)), **kw)


def away_part(z0):
    """Faye 出门时贴在笔记本封面上的便签，上面两行手写的字（酒红色的短划）。z0 是桌面高度。"""
    cx, cy, hl, hw = NOTE_AWAY
    zc = z0 + NOTE[4]

    def away(h):
        x, y, z = h.p
        lv = 2.4 + intensity(h) * 3.6
        if h.n[2] > 0.5:
            for row, (y0, y1) in ((-0.8, (-1.6, 1.8)), (0.9, (-1.6, 0.6))):
                if abs(x - cx - row) < 0.4 and y0 < y - cy < y1:
                    return 'ROSE', 2.2, 0
        return 'LINEN', lv, 0

    return Part('away_note', away, sdf=lambda p: box(p, (cx, cy, zc + 0.25), (hl, hw, 0.25)),
                aabb=((cx - hl, cy - hw, zc), (cx + hl, cy + hw, zc + 0.5)), outline=(2, 3), shadow=False)


def build():
    table = [
        Part('top', wood, sdf=sdf_top, aabb=((-TOP_R, -TOP_R, TOP_Z), (TOP_R, TOP_R, top_z1)), outline=(0, 2)),
        Part('column', wood, sdf=sdf_column, aabb=((-7, -7, 0), (7, 7, TOP_Z)), outline=(0, 2)),
        pen_part(top_z1),
    ]
    res = render(table, margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=6.0, ao_strength=0.8, cast=0.45, pad=6))
    notebook = render([notebook_part(top_z1, outline=(0, 2), shadow=False)], margin=1)
    # 冬天换成被炉（kotatsu.py），茶几这几层在冬季藏起来
    off = {'seasonOff': 'winter'}
    return (from_result('table', res, meta=off) + from_result('notebook', notebook, z_bias=1, meta=off)
            + from_result('away_note', render([away_part(top_z1)], margin=1), z_bias=2, meta={'faye': 'away', **off}))
