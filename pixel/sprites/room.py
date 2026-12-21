"""空房间：左墙、右墙、地板、踢脚线。世界原点在里侧墙角的地面上。"""

import math

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import hash01, noise3
from lib.sprite import from_result

# ---- 可调参数 ----
LX = 170          # 右墙长度（沿 x），约 2.9 米
LY = 170          # 左墙长度（沿 y）
WALL_H = 170      # 墙高，约 2.9 米
WALL_T = 6        # 墙厚
FLOOR_T = 6       # 地板厚
BASE_H = 5        # 踢脚线高
BASE_T = 1.5      # 踢脚线厚
PLANK_W = 12      # 地板条宽（沿 y）
PLANK_L = 56      # 地板条长（沿 x）
SEED = 11

WALL_LEVEL = (3.0, 2.4)   # 墙面色阶 = a + 受光 * b
CORNER_AO = 18            # 墙角暗下去的范围
FLOOR_AO = 16


def _wall(h):
    x, y, z = h.p
    n = h.n
    if n[2] > 0.5:  # 墙顶封边
        return 'WOOD', 4.6, 0.5
    on_left = n[0] > 0.5 and x < 1  # 左墙内侧
    on_right = n[1] > 0.5 and y < 1  # 右墙内侧
    if not (on_left or on_right):  # 墙的切面
        return 'CREAM', 1.4 + intensity(h) * 2.2, 0.5
    a, b = WALL_LEVEL
    lv = a + intensity(h) * b
    along = y if on_left else x
    lv -= 0.9 * math.exp(-along / CORNER_AO)      # 里侧墙角
    lv -= 0.6 * math.exp(-z / 10)                  # 墙脚
    lv -= 0.5 * z / WALL_H                         # 越往上越暗一点
    return 'CREAM', lv, 0.6


def _baseboard(h):
    if h.n[2] > 0.5:
        return 'WOOD', 4.8, 0.3
    return 'WOOD', 2.6 + intensity(h) * 1.4, 0.3


def _floor(h):
    x, y, _ = h.p
    if h.n[2] < 0.5:  # 地板侧面
        return 'WOOD', 1.4 + intensity(h) * 2.0, 0.4
    row = math.floor(y / PLANK_W)
    off = hash01(row, 0, 0, SEED) * PLANK_L
    idx = math.floor((x + off) / PLANK_L)
    lv = 3.9 + (hash01(row, idx, 1, SEED) - 0.5) * 0.7          # 每块板深浅不同
    lv += (noise3(x * 0.06, y * 0.8, row, SEED) - 0.5) * 0.7     # 顺着板的木纹
    if y - row * PLANK_W < 1:
        lv -= 1.3                                                # 板缝
    elif (x + off) - idx * PLANK_L < 1:
        lv -= 1.2                                                # 板头接缝
    lv -= 1.3 * min(1.0, math.exp(-x / FLOOR_AO) + math.exp(-y / FLOOR_AO))
    return 'OAK', lv, 1.0


def build():
    t, ft = WALL_T, FLOOR_T
    parts = [
        Part('floor', _floor, box=((-t, -t, -ft), (LX, LY, 0)), outline=(0, 1), shadow=False),
        Part('wall_left', _wall, box=((-t, -t, 0), (0, LY, WALL_H)), outline=(1, 2), shadow=False),
        Part('wall_right', _wall, box=((0, -t, 0), (LX, 0, WALL_H)), outline=(1, 2), shadow=False),
        Part('base_left', _baseboard, box=((0, 0, 0), (BASE_T, LY, BASE_H)), shadow=False),
        Part('base_right', _baseboard, box=((0, 0, 0), (LX, BASE_T, BASE_H)), shadow=False),
    ]
    return from_result('room', render(parts, margin=0, seed=SEED), layer='floor')
