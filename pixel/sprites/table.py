"""沙发边的圆形小茶几（木质，单柱脚），上面放一支笔和一本笔记本。笔记本是旧博客的入口，单独一层方便点击。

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
note_z = top_z1 + NOTE[4]   # 笔记本封面的高度


def sdf_top(p):
    radial = math.hypot(p[0], p[1]) - TOP_R
    vert = abs(p[2] - (TOP_Z + TOP_T / 2)) - TOP_T / 2
    return min(max(radial, vert), 0.0) + math.hypot(max(radial, 0.0), max(vert, 0.0))


def sdf_column(p):
    return lathe_z(p, 0, 0, 0, COLUMN)


def sdf_pen(p):
    return capsule(p, (4.5, -8, top_z1 + 0.6), (9.5, -2.5, top_z1 + 0.6), 0.6)


def wood(h):
    lv = 1.0 + intensity(h) * 5.0
    if h.n[2] > 0.6 and h.p[2] > TOP_Z:
        lv += 0.3
    return 'WOOD', lv, 0.4


def pen(h):
    return 'SAGE', 1.0 + intensity(h) * 4.0, 0


def sdf_note(p):
    cx, cy, hl, hw, t = NOTE
    return box(p, (cx, cy, top_z1 + t / 2), (hl, hw, t / 2))


def note(h):
    x, y, z = h.p
    cx, cy, hl, hw, t = NOTE
    lv = 0.9 + intensity(h) * 4.8
    if h.n[2] > 0.5:
        if abs(x - (cx + hl - 2.5)) < 0.6:
            return 'SAGE', lv - 1.2, 0  # 松紧带
        return 'ROSE', lv, 0.3
    if z < top_z1 + t - 0.5 and z > top_z1 + 0.5 and not (h.n[1] > 0.5 and y < cy):
        return 'LINEN', lv + 0.4, 0  # 书页
    return 'ROSE', lv - 0.6, 0


def sdf_away(p):
    cx, cy, hl, hw = NOTE_AWAY
    return box(p, (cx, cy, note_z + 0.25), (hl, hw, 0.25))


def away(h):
    """便签纸，上面两行手写的字（酒红色的短划）。"""
    x, y, z = h.p
    cx, cy, hl, hw = NOTE_AWAY
    lv = 2.4 + intensity(h) * 3.6
    if h.n[2] > 0.5:
        for row, (y0, y1) in ((-0.8, (-1.6, 1.8)), (0.9, (-1.6, 0.6))):
            if abs(x - cx - row) < 0.4 and y0 < y - cy < y1:
                return 'ROSE', 2.2, 0
    return 'LINEN', lv, 0


def build():
    table = [
        Part('top', wood, sdf=sdf_top, aabb=((-TOP_R, -TOP_R, TOP_Z), (TOP_R, TOP_R, top_z1)), outline=(0, 2)),
        Part('column', wood, sdf=sdf_column, aabb=((-7, -7, 0), (7, 7, TOP_Z)), outline=(0, 2)),
        Part('pen', pen, sdf=sdf_pen, aabb=((3.5, -9, top_z1), (10.5, -1.5, top_z1 + 1.4)), outline=(0, 1)),
    ]
    cx, cy, hl, hw, t = NOTE
    notebook = [
        Part('notebook', note, sdf=sdf_note,
             aabb=((cx - hl, cy - hw, top_z1), (cx + hl, cy + hw, top_z1 + t)), outline=(0, 2), shadow=False),
    ]
    res = render(table, margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=6.0, ao_strength=0.8, cast=0.45, pad=6))
    cx, cy, hl, hw = NOTE_AWAY
    note_away = [Part('away_note', away, sdf=sdf_away,
                      aabb=((cx - hl, cy - hw, note_z), (cx + hl, cy + hw, note_z + 0.5)), outline=(2, 3), shadow=False)]
    return (from_result('table', res) + from_result('notebook', render(notebook, margin=1), z_bias=1)
            + from_result('away_note', render(note_away, margin=1), z_bias=2, meta={'faye': 'away'}))
