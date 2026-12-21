"""等距坐标换算。

世界坐标（单位约 1/58 米）：
- 原点在房间最里面的墙角，地面高度。
- x 沿右墙往前（屏幕右下），y 沿左墙往前（屏幕左下），z 向上。
- 观察者在 +x +y +z 方向很远处，看得见的面只有 +x、+y、+z 三种朝向。

屏幕坐标（逻辑像素）：
    u = x - y
    v = (x + y) / 2 - z
沿 x 或 y 轴每走 2 像素横向、1 像素纵向，正好是 2:1 等距线。
"""

import math

INV_SQRT3 = 1 / math.sqrt(3)
# 指向观察者的单位向量
VIEW = (INV_SQRT3, INV_SQRT3, INV_SQRT3)


def to_screen(x, y, z=0.0):
    return x - y, (x + y) / 2 - z


def ray_base(u, v):
    """屏幕点 (u, v) 对应视线与 z=0 平面的交点。

    视线上的点为 (x0 + s, y0 + s, s)，s 越大离观察者越近。
    """
    return v + u / 2, v - u / 2


def depth(x, y, z=0.0):
    """越大越靠前（离观察者越近）。"""
    return x + y + z


def check_floor_pos(x, y):
    """物件落地点必须投影到整数像素，否则 2:1 台阶会错位。"""
    if x != int(x) or y != int(y) or (int(x) + int(y)) % 2:
        raise ValueError(f'floor position ({x}, {y}) must be integers with an even sum')


# ---- 贴墙变形：屏幕像素 <-> 墙面上的二维坐标 ----

def left_wall_point(u, v, x=0.0):
    """左墙（x 为常数的平面）上，屏幕点 (u, v) 对应的墙面坐标 (y, z)。"""
    y = x - u
    return y, (x + y) / 2 - v


def right_wall_point(u, v, y=0.0):
    """右墙（y 为常数的平面）上，屏幕点 (u, v) 对应的墙面坐标 (x, z)。"""
    x = u + y
    return x, (x + y) / 2 - v
