"""冬季壁炉台装饰：高低错落的小蜡烛（带 3 帧微弱跳动火苗）、茂密的冬青枝松果花带，以及烟囱壁上的冬青花环。

本地坐标和 fireplace.py 一致（原点在右墙面 y=0、壁炉中线地面处），落地点也是 (80, 0)。
通过 cutout 借用壁炉的壁炉架和烟囱壁做遮挡与投影，只输出装饰本身的像素，挂上 season='winter'，
前端按季节日期决定是否显示。

输出的层：
- mantel_winter：壁炉台上的蜡烛、松果、茂密冬青枝、红果，以及烟囱壁上的冬青花环
- mantel_candles_flame：3 帧微弱跳动的火苗（emissive 层，夜里不被压暗）
"""

import math

from lib import iso, palette
from lib.render import Part, render
from lib.shade import intensity
from lib.shape import capsule, cylinder_z, hash01, lathe_z
from lib.sprite import Sprite, cutout, paint, sheet
from sprites import fireplace

SEED = 1224
TOP_Z = fireplace.MANTEL_Z + 5  # 壁炉架顶面高度 = 71
BREAST_Y = fireplace.BREAST_D   # 烟囱壁正面 y = 8

FLAME_FRAMES = 3
FLAME_MS = 260

# 烟囱壁上的冬青花环参数（正中悬挂在壁炉台上方）
WREATH_CX = 0.0
WREATH_CZ = 114.0
WREATH_R = 11.2
WREATH_TUBE = 3.4

# (x, y, 半径, 高度, 色阶) —— 左右错落的一组小蜡烛，留出中间放松果与冬青枝
CANDLES = [
    (-22.5, 13.4, 1.55, 5.2, 'LINEN'),
    (-18.2, 11.4, 1.95, 11.2, 'FLUFF'),
    (-13.8, 13.6, 1.75, 7.6, 'CREAM'),
    (16.2, 11.6, 1.90, 9.2, 'FLUFF'),
    (20.6, 13.6, 1.60, 5.8, 'LINEN'),
]

# 松果：(x, y, 大小缩放)
PINECONES = [
    (-5.6, 13.4, 1.0),
    (2.6, 12.8, 0.94),
    (9.6, 14.0, 0.88),
]

# 茂密的冬青枝主干与垂坠枝条（铺满壁炉台并多处垂过前沿）
SPRIGS = [
    # 后排打底长枝
    ((-31.5, 12.6, TOP_Z + 1.0), (-23.0, 14.2, TOP_Z + 1.3)),
    ((-23.0, 14.2, TOP_Z + 1.3), (-13.5, 14.8, TOP_Z + 1.4)),
    ((-13.5, 14.8, TOP_Z + 1.4), (-3.0, 15.2, TOP_Z + 1.4)),
    ((-3.0, 15.2, TOP_Z + 1.4), (7.5, 15.0, TOP_Z + 1.4)),
    ((7.5, 15.0, TOP_Z + 1.4), (17.5, 14.6, TOP_Z + 1.3)),
    ((17.5, 14.6, TOP_Z + 1.3), (30.5, 13.0, TOP_Z + 1.0)),
    # 前排沿壁炉台外沿加厚
    ((-28.0, 15.4, TOP_Z + 1.1), (-16.0, 16.4, TOP_Z + 1.2)),
    ((-16.0, 16.4, TOP_Z + 1.2), (-4.0, 16.6, TOP_Z + 1.3)),
    ((-4.0, 16.6, TOP_Z + 1.3), (8.5, 16.4, TOP_Z + 1.2)),
    ((8.5, 16.4, TOP_Z + 1.2), (24.0, 15.8, TOP_Z + 1.1)),
    # 多处垂过壁炉台前沿的小枝条（更有垂坠感）
    ((-27.5, 15.6, TOP_Z + 0.8), (-28.8, 17.8, TOP_Z - 3.0)),
    ((-17.5, 16.2, TOP_Z + 1.0), (-16.4, 18.0, TOP_Z - 2.4)),
    ((-9.2, 16.4, TOP_Z + 1.0), (-7.8, 18.2, TOP_Z - 3.2)),
    ((-1.0, 16.6, TOP_Z + 1.0), (0.2, 18.2, TOP_Z - 2.6)),
    ((6.8, 16.4, TOP_Z + 1.0), (8.2, 18.1, TOP_Z - 3.0)),
    ((15.2, 16.0, TOP_Z + 1.0), (16.4, 17.9, TOP_Z - 2.2)),
    ((25.5, 15.4, TOP_Z + 0.8), (27.2, 17.7, TOP_Z - 2.8)),
]

# 冬青叶簇：(中心 x, y, z, 方向 dx, dy, dz, 半径) —— 更饱满的多层枝叶
LEAVES = [
    (-31.0, 13.2, TOP_Z + 1.1, -1.6, 1.4, 0.5, 1.45),
    (-28.2, 14.8, TOP_Z + 1.3, 1.3, 1.6, 0.4, 1.55),
    (-28.4, 17.0, TOP_Z - 1.2, -0.5, 1.3, -1.4, 1.35),
    (-25.2, 15.2, TOP_Z + 1.4, -1.4, 1.7, 0.6, 1.55),
    (-22.0, 15.6, TOP_Z + 1.3, 1.5, 1.6, 0.5, 1.5),
    (-19.5, 15.8, TOP_Z + 1.5, -1.2, 1.8, 0.7, 1.55),
    (-16.8, 17.2, TOP_Z - 0.8, 0.6, 1.3, -1.3, 1.35),
    (-15.2, 15.8, TOP_Z + 1.4, 1.4, 1.6, 0.6, 1.6),
    (-12.2, 15.6, TOP_Z + 1.6, -1.3, 1.8, 0.7, 1.6),
    (-9.4, 16.2, TOP_Z + 1.4, 1.5, 1.6, 0.4, 1.6),
    (-8.2, 17.4, TOP_Z - 1.3, 0.7, 1.2, -1.4, 1.4),
    (-6.0, 16.0, TOP_Z + 1.5, -1.4, 1.7, 0.6, 1.55),
    (-3.2, 15.8, TOP_Z + 1.6, 1.6, 1.5, 0.7, 1.65),
    (-0.5, 16.4, TOP_Z + 1.4, -1.3, 1.7, 0.5, 1.6),
    (0.0, 17.5, TOP_Z - 1.0, 0.5, 1.2, -1.3, 1.35),
    (2.4, 16.0, TOP_Z + 1.5, 1.5, 1.6, 0.6, 1.55),
    (5.2, 15.8, TOP_Z + 1.6, -1.3, 1.8, 0.5, 1.6),
    (7.6, 17.3, TOP_Z - 1.2, 0.7, 1.2, -1.4, 1.4),
    (8.6, 15.8, TOP_Z + 1.5, 1.4, 1.6, 0.6, 1.6),
    (11.6, 15.6, TOP_Z + 1.5, -1.2, 1.8, 0.6, 1.55),
    (14.6, 15.8, TOP_Z + 1.4, 1.4, 1.6, 0.5, 1.55),
    (15.8, 17.1, TOP_Z - 0.8, 0.6, 1.2, -1.2, 1.35),
    (18.4, 15.4, TOP_Z + 1.4, -1.2, 1.7, 0.5, 1.5),
    (21.8, 15.2, TOP_Z + 1.3, 1.5, 1.5, 0.5, 1.5),
    (24.6, 14.8, TOP_Z + 1.3, -1.3, 1.6, 0.5, 1.5),
    (26.6, 16.8, TOP_Z - 1.0, 0.7, 1.2, -1.3, 1.35),
    (29.2, 13.6, TOP_Z + 1.1, 1.5, 1.4, 0.4, 1.45),
]

# 红冬青果：成簇点缀在枝叶间
BERRIES = [
    (-28.4, 16.2, TOP_Z + 2.0), (-27.4, 16.7, TOP_Z + 1.4),
    (-21.0, 16.2, TOP_Z + 2.3), (-20.0, 16.5, TOP_Z + 2.1),
    (-12.4, 16.5, TOP_Z + 2.4), (-11.3, 16.1, TOP_Z + 2.6), (-11.6, 17.0, TOP_Z + 1.9),
    (-7.8, 17.8, TOP_Z - 0.6), (-3.8, 16.8, TOP_Z + 2.4), (-2.8, 16.4, TOP_Z + 2.6),
    (3.8, 16.6, TOP_Z + 2.4), (4.8, 16.2, TOP_Z + 2.6), (7.6, 17.7, TOP_Z - 0.4),
    (12.2, 16.4, TOP_Z + 2.4), (13.2, 16.0, TOP_Z + 2.6),
    (19.2, 16.0, TOP_Z + 2.2), (20.2, 15.7, TOP_Z + 2.3),
    (25.8, 16.2, TOP_Z + 1.9), (26.6, 16.8, TOP_Z + 1.2),
]

# 奶油小白果点缀（呼应参考图里的浅色亮点）
WHITE_BUDS = [
    (-24.2, 16.4, TOP_Z + 2.2), (-14.8, 16.8, TOP_Z + 2.1), (-5.2, 16.9, TOP_Z + 2.2),
    (1.2, 17.0, TOP_Z + 1.8), (9.8, 16.8, TOP_Z + 2.1), (16.4, 16.8, TOP_Z + 1.6),
    (23.4, 16.0, TOP_Z + 2.0),
]


def _candle_mat(ramp, z_top):
    def mat(hit):
        lv = 3.2 + intensity(hit) * 3.0
        if hit.p[2] > z_top - 2.0:
            lv += 0.6
        if hit.n[2] > 0.5:
            return 'LANTERN', 4.6 + intensity(hit) * 1.4, 0.2
        return ramp, lv, 0.3
    return mat


def _pinecone_mat(cx, cy, z0):
    def mat(hit):
        x, y, z = hit.p
        ang = math.atan2(y - cy, x - cx)
        ring = math.floor((z - z0) * 1.6)
        scale = math.floor(ang * 2.5 + (ring % 2) * 0.5)
        bump = hash01(ring, scale, 0, SEED)
        lv = 0.8 + intensity(hit) * 3.2 + (bump - 0.4) * 1.6
        if (z - z0) * 1.6 - ring > 0.72:
            lv += 0.7
        return 'WOOD', lv, 0.4
    return mat


def _leaf_mat(hit):
    x, y, z = hit.p
    n = hash01(math.floor(x * 1.15), math.floor(y * 1.15), math.floor(z * 1.15), SEED)
    # 混一点 SAGE 浅灰绿做受光叶片层次，还原参考图的松针/冬青质感
    if n > 0.68 and intensity(hit) > 0.38:
        return 'SAGE', 2.6 + intensity(hit) * 2.6, 0.3
    lv = 1.1 + intensity(hit) * 3.5 + (n - 0.5) * 1.3
    return 'LEAF', lv, 0.3


def _berry_mat(hit):
    # 偏暖的冬青浆果红，带一点高光
    if intensity(hit) > 0.62:
        return 'PINK', 3.4, 0.1
    return 'FIRE', 0.8 + intensity(hit) * 1.6, 0.2


def _bud_mat(hit):
    return 'FLUFF', 4.4 + intensity(hit) * 1.8, 0.2


def _ribbon_mat(hit):
    # 温暖的浆果红蝴蝶结，在奶油烟囱壁上清晰又柔和
    lv = 1.6 + intensity(hit) * 2.8
    return 'PINK', lv, 0.25


def _wreath_parts():
    """烟囱壁正中的冬青花环：有机松叶环、红果簇、奶油小花蕾与顶部蝴蝶结。"""
    parts = []
    cx, cy, cz = WREATH_CX, BREAST_Y + 1.3, WREATH_CZ
    r_ring = WREATH_R

    # 1. 花环主体：28 簇顺时针交叠的松叶/冬青叶，外缘带自然锯齿起伏
    num_tufts = 28
    for k in range(num_tufts):
        ang = (k / num_tufts) * math.tau
        tx = -math.sin(ang)
        tz = math.cos(ang)
        rx = math.cos(ang)
        rz = math.sin(ang)
        jit_r = (hash01(k, 1, 0, SEED) - 0.5) * 1.6
        jit_y = (hash01(k, 2, 0, SEED) - 0.5) * 0.9
        rad = 1.9 + hash01(k, 3, 0, SEED) * 0.75

        mx = cx + rx * (r_ring + jit_r)
        my = cy + 0.5 + jit_y
        mz = cz + rz * (r_ring + jit_r)
        # 每簇枝叶沿切线略微向外张开
        dx = tx * 1.9 + rx * 0.65
        dz = tz * 1.9 + rz * 0.65
        a = (mx - dx, my - 0.35, mz - dz)
        b = (mx + dx, my + 0.45, mz + dz)
        lo = tuple(min(a[i], b[i]) - rad - 0.2 for i in range(3))
        hi = tuple(max(a[i], b[i]) + rad + 0.2 for i in range(3))
        parts.append(Part(f'winter_wreath_leaf_{k}', _leaf_mat,
                          sdf=lambda p, a=a, b=b, r=rad: capsule(p, a, b, r),
                          aabb=(lo, hi), outline=(0, 3)))

        # 外缘多加几片俏皮伸出的小叶尖，打破生硬圆边
        if k % 2 == 0:
            ex = cx + rx * (r_ring + 2.3 + jit_r * 0.5)
            ez = cz + rz * (r_ring + 2.3 + jit_r * 0.5)
            ea = (mx, my + 0.2, mz)
            eb = (ex + tx * 0.8, my + 0.6, ez + tz * 0.8)
            er = 1.25
            lo2 = tuple(min(ea[i], eb[i]) - er - 0.2 for i in range(3))
            hi2 = tuple(max(ea[i], eb[i]) + er + 0.2 for i in range(3))
            parts.append(Part(f'winter_wreath_tip_{k}', _leaf_mat,
                              sdf=lambda p, a=ea, b=eb, r=er: capsule(p, a, b, r),
                              aabb=(lo2, hi2), outline=(0, 3)))

    # 2. 花环上的红冬青果（6 组小簇，避开正顶部蝴蝶结位置）
    berry_angles = (0.35, 1.05, 2.05, 2.85, 3.85, 4.75, 5.55)
    for idx, ang in enumerate(berry_angles):
        bx0 = cx + math.cos(ang) * (r_ring + 0.4)
        bz0 = cz + math.sin(ang) * (r_ring + 0.4)
        by0 = cy + 2.5
        for sub, (ox, oz) in enumerate(((0.0, 0.0), (1.1, -0.7), (-0.8, -1.0))):
            if sub == 2 and idx % 2 == 1:
                continue
            bx, by, bz = bx0 + ox, by0 + (0.2 if sub == 0 else 0.0), bz0 + oz
            br = 0.82
            parts.append(Part(f'winter_wreath_berry_{idx}_{sub}', _berry_mat,
                              sdf=lambda p, c=(bx, by, bz), r=br: math.dist(p, c) - r,
                              aabb=((bx - br, by - br, bz - br), (bx + br, by + br, bz + br)),
                              outline=(0, 2)))

    # 3. 奶油小白果点缀（与红果错开）
    for idx, ang in enumerate((0.0, 0.72, 2.45, 3.35, 4.30, 5.15, 5.95)):
        wx = cx + math.cos(ang) * (r_ring - 0.3)
        wz = cz + math.sin(ang) * (r_ring - 0.3)
        wy = cy + 2.6
        wr = 0.72
        parts.append(Part(f'winter_wreath_bud_{idx}', _bud_mat,
                          sdf=lambda p, c=(wx, wy, wz), r=wr: math.dist(p, c) - r,
                          aabb=((wx - wr, wy - wr, wz - wr), (wx + wr, wy + wr, wz + wr)),
                          outline=(0, 2)))

    # 4. 顶部丝带蝴蝶结（在右墙平面内对称：左右蝶翼 + 中心结 + 两条微垂飘带）
    bx, by, bz = cx, cy + 2.8, cz + r_ring + 0.8
    bow_segs = [
        # 左蝶翼（上下边沿 + 外侧弧边，围出利落的蝴蝶结耳）
        ((bx - 0.9, by, bz + 0.3), (bx - 4.8, by - 0.1, bz + 1.5), 0.95),
        ((bx - 0.9, by, bz - 0.3), (bx - 4.8, by - 0.1, bz - 1.5), 0.95),
        ((bx - 4.8, by - 0.1, bz + 1.3), (bx - 4.8, by - 0.1, bz - 1.3), 1.0),
        # 右蝶翼
        ((bx + 0.9, by, bz + 0.3), (bx + 4.8, by - 0.1, bz + 1.5), 0.95),
        ((bx + 0.9, by, bz - 0.3), (bx + 4.8, by - 0.1, bz - 1.5), 0.95),
        ((bx + 4.8, by - 0.1, bz + 1.3), (bx + 4.8, by - 0.1, bz - 1.3), 1.0),
        # 两条垂下的丝带尾巴
        ((bx - 0.6, by + 0.1, bz - 0.9), (bx - 2.4, by + 0.2, bz - 5.8), 0.9),
        ((bx + 0.6, by + 0.1, bz - 0.9), (bx + 2.4, by + 0.2, bz - 5.8), 0.9),
    ]
    for idx, (a, b, r) in enumerate(bow_segs):
        lo = tuple(min(a[i], b[i]) - r - 0.2 for i in range(3))
        hi = tuple(max(a[i], b[i]) + r + 0.2 for i in range(3))
        parts.append(Part(f'winter_bow_{idx}', _ribbon_mat,
                          sdf=lambda p, a=a, b=b, r=r: capsule(p, a, b, r),
                          aabb=(lo, hi), outline=(0, 2)))
    # 中心结（稍微靠前一点盖住接缝）
    kr = 1.45
    parts.append(Part('winter_bow_knot', _ribbon_mat,
                      sdf=lambda p: math.dist(p, (bx, by + 0.6, bz)) - kr,
                      aabb=((bx - kr, by + 0.6 - kr, bz - kr), (bx + kr, by + 0.6 + kr, bz + kr)),
                      outline=(0, 2)))

    return parts


def _decor_parts():
    parts = _wreath_parts()

    # 1. 冬青枝与茂密叶片
    for idx, (a, b) in enumerate(SPRIGS):
        lo = tuple(min(a[i], b[i]) - 1.4 for i in range(3))
        hi = tuple(max(a[i], b[i]) + 1.4 for i in range(3))
        parts.append(Part(f'winter_stem_{idx}', _leaf_mat,
                          sdf=lambda p, a=a, b=b: capsule(p, a, b, 0.95),
                          aabb=(lo, hi), outline=(0, 3)))

    for idx, (lx, ly, lz, dx, dy, dz, r) in enumerate(LEAVES):
        a = (lx - dx * 0.65, ly - dy * 0.65, lz - dz * 0.45)
        b = (lx + dx * 0.85, ly + dy * 0.85, lz + dz * 0.65)
        lo = tuple(min(a[i], b[i]) - r - 0.3 for i in range(3))
        hi = tuple(max(a[i], b[i]) + r + 0.3 for i in range(3))
        parts.append(Part(f'winter_leaf_{idx}', _leaf_mat,
                          sdf=lambda p, a=a, b=b, r=r: capsule(p, a, b, r),
                          aabb=(lo, hi), outline=(0, 3)))

    # 2. 冬青红果与奶油小白果
    for idx, (bx, by, bz) in enumerate(BERRIES):
        r = 0.82
        parts.append(Part(f'winter_berry_{idx}', _berry_mat,
                          sdf=lambda p, c=(bx, by, bz), r=r: math.dist(p, c) - r,
                          aabb=((bx - r, by - r, bz - r), (bx + r, by + r, bz + r)),
                          outline=(0, 2)))

    for idx, (wx, wy, wz) in enumerate(WHITE_BUDS):
        r = 0.72
        parts.append(Part(f'winter_bud_{idx}', _bud_mat,
                          sdf=lambda p, c=(wx, wy, wz), r=r: math.dist(p, c) - r,
                          aabb=((wx - r, wy - r, wz - r), (wx + r, wy + r, wz + r)),
                          outline=(0, 2)))

    # 3. 松果（旋转体，中间鼓、顶略尖）
    for idx, (px, py, sc) in enumerate(PINECONES):
        prof = [r * sc for r in (0.9, 1.7, 2.0, 1.85, 1.45, 0.9, 0.3)]
        h = len(prof) - 1
        rmax = max(prof) + 0.4
        parts.append(Part(f'winter_cone_{idx}', _pinecone_mat(px, py, TOP_Z),
                          sdf=lambda p, px=px, py=py, prof=prof: lathe_z(p, px, py, TOP_Z, prof),
                          aabb=((px - rmax, py - rmax, TOP_Z), (px + rmax, py + rmax, TOP_Z + h)),
                          outline=(0, 3)))

    # 4. 蜡烛 + 烛芯
    for idx, (cx, cy, r, h, ramp) in enumerate(CANDLES):
        z1 = TOP_Z + h
        parts.append(Part(f'winter_holder_{idx}',
                          lambda hit: ('OAK', 1.8 + intensity(hit) * 3.0, 0.3),
                          sdf=lambda p, cx=cx, cy=cy, r=r + 0.45: cylinder_z(p, cx, cy, TOP_Z, TOP_Z + 0.7, r),
                          aabb=((cx - r - 0.6, cy - r - 0.6, TOP_Z), (cx + r + 0.6, cy + r + 0.6, TOP_Z + 0.8)),
                          outline=(0, 3)))
        parts.append(Part(f'winter_candle_{idx}', _candle_mat(ramp, z1),
                          sdf=lambda p, cx=cx, cy=cy, r=r, z1=z1: cylinder_z(p, cx, cy, TOP_Z + 0.6, z1, r),
                          aabb=((cx - r - 0.2, cy - r - 0.2, TOP_Z + 0.5), (cx + r + 0.2, cy + r + 0.2, z1 + 0.2)),
                          outline=(0, 4)))
        parts.append(Part(f'winter_wick_{idx}',
                          lambda hit: ('SOOT', 1.2, 0),
                          sdf=lambda p, cx=cx, cy=cy, z1=z1: capsule(p, (cx, cy, z1), (cx, cy, z1 + 1.0), 0.28),
                          aabb=((cx - 0.5, cy - 0.5, z1 - 0.2), (cx + 0.5, cy + 0.5, z1 + 1.3)),
                          outline=None, shadow=False))

    return parts


def _flame_frames():
    """3 帧微弱跳动的小蜡烛火苗，直接画在屏幕像素上（emissive 层）。"""
    tips = [iso.to_screen(cx, cy, TOP_Z + h + 1.2) for cx, cy, _, h, _ in CANDLES]
    umin = math.floor(min(u for u, _ in tips)) - 4
    umax = math.ceil(max(u for u, _ in tips)) + 4
    vmin = math.floor(min(v for _, v in tips)) - 7
    vmax = math.ceil(max(v for _, v in tips)) + 3
    w, h = umax - umin, vmax - vmin

    sways = ((0, 0), (0, -1), (1, 0))
    core = palette.pick('FIRE', 6) + (255,)
    mid = palette.pick('FIRE', 5) + (255,)
    outer = palette.pick('FIRE', 4) + (235,)
    halo = palette.pick('LANTERN', 4) + (90,)

    frames = []
    for k in range(FLAME_FRAMES):
        pxmap = {}
        for idx, (tu, tv) in enumerate(tips):
            cu, cv = round(tu), round(tv)
            dx, dy = sways[(k + idx) % FLAME_FRAMES]
            for gu, gv in ((cu - 1, cv - 1), (cu + 1, cv - 1), (cu, cv), (cu + dx, cv - 3 + dy)):
                pxmap.setdefault((gu, gv), halo)
            pxmap[(cu, cv - 1)] = core
            pxmap[(cu, cv - 2)] = mid
            pxmap[(cu + dx, cv - 3 + dy)] = outer
            if (k + idx) % 3 == 1:
                pxmap[(cu, cv - 2)] = core
                pxmap[(cu + dx, cv - 4)] = halo
        frames.append(paint(umin, vmin, w, h, lambda u, v, i, j, m=pxmap: m.get((math.floor(u), math.floor(v)))))

    return sheet(frames), (-umin, -vmin), tips


def build():
    # 借用壁炉的壁炉架和烟囱壁做遮挡与投影，只裁出 winter_ 零件
    occluders = [p for p in fireplace._parts() if p.name in ('mantel', 'mantel_lip', 'breast', 'body')]
    res = render(occluders + _decor_parts(), margin=1, seed=SEED)
    frames, anchor = cutout([res], 'winter_')

    flame_img, flame_anchor, tips = _flame_frames()
    return [
        Sprite('mantel_winter', frames[0], anchor, z_bias=2, meta={'season': 'winter'}),
        Sprite('mantel_candles_flame', flame_img, flame_anchor, layer='emissive',
               frames=FLAME_FRAMES, frame_ms=FLAME_MS, z_bias=1,
               meta={'season': 'winter', 'points': {'candles': tips}}),
    ]
