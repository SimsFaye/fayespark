"""冬季的日式被炉（こたつ）：方形矮桌面压着一床红色被子，被子上是奶油色雪花，下摆一圈墨绿和奶油的条纹，
有点圣诞的味道。桌面上和茶几一样放笔记本、笔和泡好的那杯饮料。

本地坐标：原点在被炉底面中心，落地点和茶几（table.py）相同。所有层都挂 season='winter'，
前端在冬季显示被炉、藏起茶几；其余时间反过来。

输出的层：
- kotatsu（+ 投影）：被子、桌面和笔
- kotatsu_notebook：笔记本，旧博客的入口
- kotatsu_away_note：Faye 出门时的便签（faye: away）
- kotatsu_cup_<id>：每种饮料一杯，平时隐藏，由前端按访客选的饮料显示
"""

import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import box, hash01
from lib.sprite import from_result
from sprites import cups, table

# ---- 可调参数 ----
BOARD = 14.5       # 桌面半边长
BOARD_T = 2.0      # 桌面厚度
FUTON_Z = 19.0     # 被子在桌面下沿的高度
FUTON_TOP = 15.8   # 被子在桌面下沿处的半边长（比桌面大一点，露出被子的肩）
FUTON_FLOOR = 20.5 # 被子落到地上的半边长
CORNER_TOP, CORNER_FLOOR = 2.5, 7.0   # 被子四角的圆角半径，越往下越圆（布料在角上散开）
FOLD = 0.7         # 下摆褶皱的起伏
SEED = 1225

board_z1 = FUTON_Z + BOARD_T

# 雪花图案（7×7，# 是雪花），沿被子侧面平铺，隔行错开
FLAKE = [
    '...#...',
    '.#.#.#.',
    '..###..',
    '#######',
    '..###..',
    '.#.#.#.',
    '...#...',
]
FLAKE_DX, FLAKE_DZ = 12, 9   # 雪花横向、竖向的间距
HEM = 3.2                    # 下摆墨绿条纹的高度


def _half(z):
    """被子在高度 z 处的半边长和圆角：上面贴着桌面，往下垂、在地上铺开。"""
    t = 1 - max(0.0, min(1.0, z / FUTON_Z))
    k = t ** 1.8
    return FUTON_TOP + (FUTON_FLOOR - FUTON_TOP) * k, CORNER_TOP + (CORNER_FLOOR - CORNER_TOP) * k, t


def _around(x, y):
    """被子侧面上的横向坐标：沿着四条边连续展开，雪花和褶皱都用它。"""
    if abs(x) >= abs(y):
        return (y if x > 0 else -y) + (0 if x > 0 else 80)
    return (-x if y > 0 else x) + (40 if y > 0 else 120)


def sdf_futon(p):
    x, y, z = p
    s, r, t = _half(z)
    s += FOLD * t * math.sin(_around(x, y) * 0.55)
    qx, qy = abs(x) - (s - r), abs(y) - (s - r)
    side = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
    # 顶面在桌面下沿，边缘做成圆肩
    top = z - FUTON_Z - 0.6 * max(0.0, 1 - max(abs(x), abs(y)) / FUTON_TOP)
    return max(side * 0.8, top, -z)


def futon(h):
    x, y, z = h.p
    lv = 0.6 + intensity(h) * 4.2
    if h.n[2] > 0.6:   # 桌面下沿露出来的被子肩
        return 'PINK', lv - 0.4, 0.5
    if z < HEM:
        if 1.0 < z < 1.8:
            return 'LINEN', lv + 1.6, 0.3   # 墨绿条纹中间一道奶油线
        return 'LEAF', lv - 0.3, 0.5
    if z < HEM + 0.9:
        return 'LINEN', lv + 1.4, 0.3
    a = _around(x, y)
    row = math.floor((z - HEM - 1.5) / FLAKE_DZ)
    shift = (FLAKE_DX / 2) * (row % 2)
    cx = math.floor((a - shift) / FLAKE_DX) * FLAKE_DX + shift + FLAKE_DX / 2
    cz = HEM + 1.5 + row * FLAKE_DZ + FLAKE_DZ / 2
    i, j = round(a - cx) + 3, 3 - round(z - cz)
    if 0 <= i < 7 and 0 <= j < 7 and FLAKE[j][i] == '#' and z < FUTON_Z - 1.5:
        return 'FLUFF', lv + 2.2, 0
    # 零星的小雪点，填在大雪花之间
    if hash01(math.floor(a), math.floor(z), 0, SEED) > 0.975 and z < FUTON_Z - 1.5:
        return 'FLUFF', lv + 1.6, 0.2
    return 'PINK', lv - 0.9, 0.4


def sdf_board(p):
    return box(p, (0, 0, FUTON_Z + BOARD_T / 2), (BOARD, BOARD, BOARD_T / 2))


def board(h):
    lv = 1.0 + intensity(h) * 5.0
    if h.n[2] > 0.6:
        lv += 0.3
    return 'WOOD', lv, 0.4


def _board_parts():
    return [
        Part('board', board, sdf=sdf_board, aabb=((-BOARD, -BOARD, FUTON_Z), (BOARD, BOARD, board_z1)), outline=(0, 2)),
        table.pen_part(board_z1),
    ]


def build():
    m = FUTON_FLOOR + FOLD + 0.5
    parts = [Part('futon', futon, sdf=sdf_futon, aabb=((-m, -m, 0), (m, m, FUTON_Z + 0.7)), outline=(0, 2))]
    parts += _board_parts()
    res = render(parts, margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=6.0, ao_strength=0.8, cast=0.45, pad=6))
    winter = {'season': 'winter'}
    notebook = render([table.notebook_part(board_z1, outline=(0, 2), shadow=False)], margin=1)
    occluders = [Part('board', board, sdf=sdf_board, aabb=((-BOARD, -BOARD, FUTON_Z), (BOARD, BOARD, board_z1))),
                 table.notebook_part(board_z1), table.pen_part(board_z1)]
    return (from_result('kotatsu', res, meta=winter)
            + from_result('kotatsu_notebook', notebook, z_bias=1, meta=winter)
            + from_result('kotatsu_away_note', render([table.away_part(board_z1)], margin=1), z_bias=2,
                          meta={'faye': 'away', **winter})
            + cups.cups(occluders, board_z1, prefix='kotatsu_cup_', meta=winter))
