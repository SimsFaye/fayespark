"""三维距离场（SDF）基本形状和确定性噪声。

沙发试验里的二维距离场 + 隆起高度，在等距视角下换成真正的三维距离场：
每个零件是一个 sdf(p) -> 距离 的函数，渲染器沿视线步进求交，再用梯度求法线。
"""

import math

sqrt = math.sqrt


def box(p, c, h):
    qx = abs(p[0] - c[0]) - h[0]
    qy = abs(p[1] - c[1]) - h[1]
    qz = abs(p[2] - c[2]) - h[2]
    ox, oy, oz = max(qx, 0.0), max(qy, 0.0), max(qz, 0.0)
    return sqrt(ox * ox + oy * oy + oz * oz) + min(max(qx, qy, qz), 0.0)


def round_box(p, c, h, r):
    return box(p, c, (h[0] - r, h[1] - r, h[2] - r)) - r


def capsule(p, a, b, r):
    pax, pay, paz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    bax, bay, baz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    t = (pax * bax + pay * bay + paz * baz) / (bax * bax + bay * bay + baz * baz)
    t = max(0.0, min(1.0, t))
    dx, dy, dz = pax - bax * t, pay - bay * t, paz - baz * t
    return sqrt(dx * dx + dy * dy + dz * dz) - r


def cylinder_z(p, cx, cy, z0, z1, r):
    """竖直圆柱，底面 z0，顶面 z1。"""
    radial = math.hypot(p[0] - cx, p[1] - cy) - r
    vert = max(z0 - p[2], p[2] - z1)
    return min(max(radial, vert), 0.0) + math.hypot(max(radial, 0.0), max(vert, 0.0))


def lathe_z(p, cx, cy, z0, profile):
    """竖直旋转体（旋腿）。profile[i] 是高度 z0+i 处的半径。"""
    dz = p[2] - z0
    n = len(profile)
    zz = min(max(dz, 0.0), n - 1.0)
    i = int(zz)
    f = zz - i
    r = profile[i] * (1 - f) + profile[min(i + 1, n - 1)] * f
    radial = math.hypot(p[0] - cx, p[1] - cy) - r
    vert = max(-dz, dz - (n - 1))
    return min(max(radial, vert), 0.0) + math.hypot(max(radial, 0.0), max(vert, 0.0))


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


# ---- 确定性噪声（不用 random，同一参数永远同一结果） ----

def hash01(ix, iy, iz, seed=0):
    n = (ix * 374761393 + iy * 668265263 + iz * 1440670441 + seed * 2246822519) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def noise3(x, y, z, seed=0):
    """值噪声，返回 [0, 1]。"""
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    fz = fz * fz * (3 - 2 * fz)

    def lerp(a, b, t):
        return a + (b - a) * t

    h = hash01
    x00 = lerp(h(ix, iy, iz, seed), h(ix + 1, iy, iz, seed), fx)
    x10 = lerp(h(ix, iy + 1, iz, seed), h(ix + 1, iy + 1, iz, seed), fx)
    x01 = lerp(h(ix, iy, iz + 1, seed), h(ix + 1, iy, iz + 1, seed), fx)
    x11 = lerp(h(ix, iy + 1, iz + 1, seed), h(ix + 1, iy + 1, iz + 1, seed), fx)
    return lerp(lerp(x00, x10, fy), lerp(x01, x11, fy), fz)
