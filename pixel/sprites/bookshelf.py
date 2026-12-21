"""照片墙下面的矮书架，上面放一台唱机。

两层开放式木书架靠左墙放，开口朝 +x（屏幕右下）：
- 上层：书，书脊颜色来自 src/data/room/books.json，不够的用填充书补满，整层按颜色排；
- 下层：靠窗一侧立着一排黑胶唱片套，另一侧是一摞平放的书和几本立着的书；
- 顶上：唱机（靠窗一侧）和两本平放的书。

本地坐标：原点在书架底面中心，x 是进深（0 贴墙），y 沿墙，z 向上。

输出的层：
- bookshelf（+ 地面投影）：书架和书，点了打开书单
- turntable：唱机，sprite sheet 第 0 帧是停着（唱臂抬起），第 1 帧起是唱片在转、唱针落下
"""

import json
import math
from pathlib import Path

from lib.png import Image
from lib.render import Part, render
from lib.shade import intensity
from lib.shape import box, capsule, hash01, round_box
from lib.sprite import Sprite

HERE = Path(__file__).resolve().parent.parent
BOOKS = HERE.parent / 'src' / 'data' / 'room' / 'books.json'

# ---- 可调参数 ----
D = 16            # 进深（沿 x），约 28 厘米
W = 50            # 宽（沿 y），世界 y 80–130，正好在照片墙下面
H = 42            # 高，约 72 厘米；顶上的唱机不能碰到照片墙下沿（z 57）
T = 2             # 板厚
BACK = 1          # 背板厚
KICK = 2          # 底板离地高度（前面一条踢脚板）
MID = 22          # 中间隔板底面高度
BOOK_DEPTH = (9, 12)
BOOK_THICK = (2, 4)
BOOK_GAP_END = 4  # 上层书靠一侧排，另一侧空一点
RECORDS = 11      # 下层黑胶唱片套的张数
SEED = 71

# 书脊能用的颜色，也是书架上从左到右的排列顺序（观众看左墙时 y 越大越靠左）
SPINE_RAMPS = ['ROSE', 'BRICK', 'CLAY', 'OAK', 'LINEN', 'FLUFF', 'SAGE', 'LEAF', 'GRAY', 'SKY_NIGHT']
SPINE_LEVEL = {'LINEN': 1.2, 'FLUFF': 1.0, 'SKY_NIGHT': 1.2, 'GRAY': 0.6}   # 浅色和深色的书单独调亮度
RECORD_RAMPS = ['SOOT', 'ROSE', 'LINEN', 'SAGE', 'SOOT', 'CLAY', 'GRAY', 'SKY_DUSK', 'SOOT']

# 唱机（在书架顶上，坐标同书架）
TT = dict(x=(2, 15), y=(-23, -5), h=3.5)     # 底座
PLATTER = (8.0, -14.5, 6.2)                    # 转盘中心 x, y，半径
RECORD_R = 5.8
LABEL_R = 2.4
PIVOT = (12.8, -7.0)                           # 唱臂转轴
ARM_REST = (4.2, -6.4)                         # 抬起时唱头搁在底座边上
ARM_PLAY = (6.6, -11.0)                        # 落下时唱头在唱片上
SPIN_FRAMES = 8
SPIN_MS = 110

y0, y1 = -W / 2, W / 2
top_z = H
tt_z0 = H
tt_z1 = H + TT['h']
rec_z = tt_z1 + 1.2


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---- 书 ----

def _load_books():
    if not BOOKS.exists():
        return []
    books = json.loads(BOOKS.read_text())
    for b in books:
        if b.get('color') not in SPINE_RAMPS:
            raise ValueError(f'{BOOKS.name}: book {b.get("title")!r} has color {b.get("color")!r}; use one of {SPINE_RAMPS}')
    return books


def _upper_books():
    """上层的书：[(y 起点, 厚, 高, 进深, 色阶, 种子)]，按颜色排。"""
    inner = (y0 + T, y1 - T)
    width = inner[1] - inner[0] - BOOK_GAP_END
    cap = H - T - (MID + T)
    real = [b['color'] for b in _load_books()]
    spines = []
    k, used = 0, 0
    # 先放数据里的书，再用填充书补满
    while True:
        thick = BOOK_THICK[0] + int(hash01(k, 1, 0, SEED) * (BOOK_THICK[1] - BOOK_THICK[0] + 1))
        if used + thick > width:
            break
        color = real[k] if k < len(real) else SPINE_RAMPS[int(hash01(k, 2, 0, SEED) * len(SPINE_RAMPS))]
        height = cap - 1 - int(hash01(k, 3, 0, SEED) * 5)
        depth = BOOK_DEPTH[0] + hash01(k, 4, 0, SEED) * (BOOK_DEPTH[1] - BOOK_DEPTH[0])
        spines.append([thick, height, depth, color, k])
        used += thick
        k += 1
    if len(real) > len(spines):
        raise ValueError(f'{BOOKS.name}: {len(real)} books do not fit; the top shelf holds {len(spines)}')
    spines.sort(key=lambda s: (SPINE_RAMPS.index(s[3]), s[4]))
    out, y = [], inner[1]
    for thick, height, depth, color, k in spines:  # 从左（y 大）往右排
        out.append((y - thick, thick, height, depth, color, k))
        y -= thick
    return out


def _book_material(ramp, seed, lo, hi):
    base = SPINE_LEVEL.get(ramp, 0.9)
    band = hash01(seed, 5, 0, SEED)
    z_lo, z_hi = lo[2], hi[2]

    def mat(h):
        x, y, z = h.p
        lv = base + intensity(h) * 4.6
        if h.n[0] > 0.5:  # 书脊
            t = (z - z_lo) / (z_hi - z_lo)
            if y > hi[1] - 0.6:
                lv -= 1.6  # 和左边那本书之间的缝
            elif band < 0.5 and 0.72 < t < 0.8:
                lv += 1.3  # 书名的烫金条
            elif band >= 0.5 and (0.12 < t < 0.18 or 0.82 < t < 0.88):
                lv -= 1.0
        elif h.n[2] > 0.5:
            return 'LINEN', 3.2 + intensity(h) * 2.4, 0.3  # 书页
        return ramp, lv, 0.3
    return mat


def _book_part(name, lo, hi, ramp, seed):
    c = tuple((a + b) / 2 for a, b in zip(lo, hi))
    hh = tuple((b - a) / 2 for a, b in zip(lo, hi))
    return Part(name, _book_material(ramp, seed, lo, hi),
                sdf=lambda p, c=c, hh=hh: box(p, c, hh), aabb=(lo, hi), outline=None, crease=1)


def _books():
    parts = []
    z = MID + T
    for k, (yy, thick, height, depth, ramp, seed) in enumerate(_upper_books()):
        parts.append(_book_part(f'book{k}', (BACK, yy, z), (BACK + depth, yy + thick - 0.15, z + height), ramp, seed))

    # 下层：靠窗一侧（y 小）黑胶唱片套
    z = KICK + T
    yy = y0 + T + 0.5
    for k in range(RECORDS):
        ramp = RECORD_RAMPS[k % len(RECORD_RAMPS)]
        parts.append(_book_part(f'record{k}', (BACK, yy, z), (BACK + 13.5, yy + 1.0, z + 15), ramp, 100 + k))
        yy += 1.2
    # 一摞平放的书
    zz = z
    for k, (ramp, th) in enumerate((('SAGE', 3), ('CREAM', 2), ('ROSE', 2.5), ('GRAY', 2))):
        off = (hash01(k, 6, 0, SEED) - 0.5) * 2
        parts.append(_book_part(f'stack{k}', (BACK + 1 + off, -7 + off, zz), (BACK + 11 + off, 4 + off, zz + th), ramp, 200 + k))
        zz += th
    # 几本立着的书
    yy = 6
    for k, ramp in enumerate(('BRICK', 'OAK', 'LINEN', 'LEAF', 'CLAY')):
        thick = 2 + (k % 2)
        height = 12 + int(hash01(k, 7, 0, SEED) * 4)
        parts.append(_book_part(f'low{k}', (BACK, yy, z), (BACK + 10, yy + thick - 0.15, z + height), ramp, 300 + k))
        yy += thick
    # 顶上两本平放的书（另一侧，避开唱机）
    zz = top_z
    for k, (ramp, th) in enumerate((('CLAY', 2.5), ('LINEN', 2))):
        parts.append(_book_part(f'top{k}', (3 + k, 6 + k * 1.5, zz), (13 + k * 0.5, 17 + k, zz + th), ramp, 400 + k))
        zz += th
    return parts


# ---- 书架 ----

def _wood(h):
    x, y, z = h.p
    lv = 1.4 + intensity(h) * 4.6
    amp = 0.4 if h.n[2] > 0.5 else 0.0
    if h.n[2] > 0.5 and z > top_z - 0.5:
        lv += 0.4  # 顶面
    if h.n[0] > 0.5 and abs(x - D) < 0.5:
        lv += 0.2  # 板的正面封边
    return 'WOOD', lv, amp


def _board(name, lo, hi, outline=(0, 3)):
    c = tuple((a + b) / 2 for a, b in zip(lo, hi))
    hh = tuple((b - a) / 2 for a, b in zip(lo, hi))
    return Part(name, _wood, sdf=lambda p, c=c, hh=hh: round_box(p, c, hh, 0.3), aabb=(lo, hi), outline=outline)


def _shelf():
    return [
        _board('top', (0, y0, H - T), (D, y1, H)),
        _board('side_r', (0, y0, 0), (D, y0 + T, H - T)),
        _board('side_l', (0, y1 - T, 0), (D, y1, H - T)),
        _board('mid', (BACK, y0 + T, MID), (D - 0.5, y1 - T, MID + T)),
        _board('bottom', (BACK, y0 + T, KICK), (D - 0.5, y1 - T, KICK + T)),
        _board('kick', (BACK, y0 + T, 0), (D - 1, y1 - T, KICK)),
        _board('back', (0, y0 + T, KICK), (BACK, y1 - T, H - T), outline=None),
    ]


# ---- 唱机 ----

def _cyl(p, cx, cy, z0, z1, r):
    radial = math.hypot(p[0] - cx, p[1] - cy) - r
    vert = max(z0 - p[2], p[2] - z1)
    return min(max(radial, vert), 0.0) + math.hypot(max(radial, 0.0), max(vert, 0.0))


def _tt_body(h):
    if h.n[2] > 0.5:
        return 'LINEN', 3.4 + intensity(h) * 2.8, 0.4   # 奶油色面板
    return 'WOOD', 2.0 + intensity(h) * 4.2, 0.4          # 木头外壳


def _metal(h):
    return 'GRAY', 1.6 + intensity(h) * 5.0, 0.3


def _chrome(h):
    return 'GRAY', 3.6 + intensity(h) * 4.0, 0


def _record_mat(phase):
    cx, cy, _ = PLATTER

    def mat(h):
        x, y, z = h.p
        r = math.hypot(x - cx, y - cy)
        if h.n[2] < 0.5:
            return 'SOOT', 1.0, 0
        a = math.atan2(y - cy, x - cx) - phase
        if r < LABEL_R:  # 两色唱片标签，转起来看得出来
            if r < 0.5:
                return 'GRAY', 5, 0
            return ('ROSE', 3.0, 0) if math.cos(a) > 0 else ('LINEN', 6.0, 0)
        lv = 1.4 + (0.9 if int(r * 2.2) % 2 else 0)  # 纹路
        lv += 1.4 * max(0.0, math.cos(2 * (math.atan2(y - cy, x - cx) - 0.6))) ** 8  # 不跟着转的反光
        if abs(math.sin(a - 1.9)) < 0.18 and r > LABEL_R + 1:
            lv += 1.0  # 一道跟着转的划痕
        return 'SOOT', lv, 0.3
    return mat


def _turntable(phase, playing):
    cx, cy, pr = PLATTER
    head = ARM_PLAY if playing else ARM_REST
    arm_z = rec_z + 1.2 if playing else tt_z1 + 1.6
    (x0, x1), (ya, yb) = TT['x'], TT['y']
    parts = [
        Part('tt_body', _tt_body, sdf=lambda p: round_box(p, ((x0 + x1) / 2, (ya + yb) / 2, (tt_z0 + tt_z1) / 2),
                                                          ((x1 - x0) / 2, (yb - ya) / 2, TT['h'] / 2), 0.6),
             aabb=((x0, ya, tt_z0), (x1, yb, tt_z1)), outline=(0, 3)),
        Part('tt_platter', _metal, sdf=lambda p: _cyl(p, cx, cy, tt_z1, tt_z1 + 0.8, pr),
             aabb=((cx - pr, cy - pr, tt_z1), (cx + pr, cy + pr, tt_z1 + 0.8)), outline=(0, 4)),
        Part('tt_record', _record_mat(phase), sdf=lambda p: _cyl(p, cx, cy, tt_z1 + 0.8, rec_z, RECORD_R),
             aabb=((cx - RECORD_R, cy - RECORD_R, tt_z1 + 0.8), (cx + RECORD_R, cy + RECORD_R, rec_z)), outline=None),
        Part('tt_pivot', _metal, sdf=lambda p: _cyl(p, PIVOT[0], PIVOT[1], tt_z1, tt_z1 + 2.4, 1.3),
             aabb=((PIVOT[0] - 1.3, PIVOT[1] - 1.3, tt_z1), (PIVOT[0] + 1.3, PIVOT[1] + 1.3, tt_z1 + 2.4)), outline=(0, 4)),
        Part('tt_arm', _chrome,
             sdf=lambda p: capsule(p, (PIVOT[0], PIVOT[1], tt_z1 + 2.0), (head[0], head[1], arm_z), 0.6),
             aabb=((min(PIVOT[0], head[0]) - 1, min(PIVOT[1], head[1]) - 1, tt_z1),
                   (max(PIVOT[0], head[0]) + 1, max(PIVOT[1], head[1]) + 1, tt_z1 + 3)), outline=(0, 4)),
        Part('tt_head', lambda h: ('SOOT', 2.2 + intensity(h) * 2.5, 0),
             sdf=lambda p: round_box(p, (head[0], head[1], arm_z), (0.9, 0.9, 0.6), 0.3),
             aabb=((head[0] - 1, head[1] - 1, arm_z - 0.7), (head[0] + 1, head[1] + 1, arm_z + 0.7)), outline=(0, 2)),
    ]
    # 书架顶板只用来算接触阴影，不画出来
    return parts + [_board('top', (0, y0, H - T), (D, y1, H))]


def _cutout(results, keep):
    """几次渲染结果里只留名字以 keep 开头的像素，裁到共同的最小范围，返回 (帧列表, anchor)。"""
    boxes = []
    for res in results:
        for j, row in enumerate(res.names):
            for i, n in enumerate(row):
                if n and n.startswith(keep):
                    boxes.append((res.umin + i, res.vmin + j))
    umin = min(b[0] for b in boxes)
    vmin = min(b[1] for b in boxes)
    w = max(b[0] for b in boxes) - umin + 1
    h = max(b[1] for b in boxes) - vmin + 1
    frames = []
    for res in results:
        img = Image(w, h)
        for j, row in enumerate(res.names):
            for i, n in enumerate(row):
                if n and n.startswith(keep):
                    img.px[res.vmin + j - vmin][res.umin + i - umin] = res.img.px[j][i]
        frames.append(img)
    return frames, (-umin, -vmin)


def build():
    from lib.sprite import sheet

    res = render(_shelf() + _books(), margin=2, seed=SEED,
                 floor_shadow=dict(alpha=110, ao=6.0, ao_strength=0.85, cast=0.4, pad=5))
    out = [Sprite('bookshelf', res.img, res.anchor), Sprite('bookshelf_shadow', res.shadow, res.anchor, layer='shadow')]

    renders = [render(_turntable(0.0, False), margin=1, seed=SEED)]
    for k in range(SPIN_FRAMES):
        renders.append(render(_turntable(-k * 2 * math.pi / SPIN_FRAMES, True), margin=1, seed=SEED))
    frames, anchor = _cutout(renders, 'tt_')
    out.append(Sprite('turntable', sheet(frames), anchor, frames=len(frames), frame_ms=SPIN_MS, z_bias=1,
                      meta={'player': True}))
    return out
