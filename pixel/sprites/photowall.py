"""左墙上的照片墙：一大片拍立得、胶带和图钉、串灯、上锁的小相册、纪念品明信片。

参考 Life is Strange 里 Max 的墙：照片一张挨一张贴满一面墙，个个有点歪，暖黄的纸灯笼串灯从上面垂下来。

本地坐标就是世界坐标：左墙面 x=0，y 沿墙往前，z 向上。墙上的东西先画成平面贴图
（{(y 格, z 格): 颜色}），再用 on_left_wall 变形到屏幕上。观众看左墙时，y 越大越靠左，
所以照片的“左边”是 y 大的一侧。

输出的层，从下到上：
- photowall：填充用的小照片（不能点）
- photo_<id>：能点开的照片，每张一层
- postcard_<id>：纪念品明信片（src/data/room/souvenirs.json），日期到了前端才显示
- album：上锁的小相册，点了去 photos.fayespark.com
- photowall_string：串灯的电线，垂到地上的插头
- lights：纸灯笼，自发光（emissive 层，夜里不被压暗）
另外把每张能点开的照片的 96×96 像素版写到 public/room/photos/，给弹窗用。
"""

import json
import math
import re
from pathlib import Path

from lib import iso, palette
from lib.png import Image, load
from lib.scene import scene
from lib.shade import dither
from lib.shape import hash01
from lib.sprite import Sprite, on_left_wall, paint

HERE = Path(__file__).resolve().parent.parent
PHOTOS_DIR = HERE / 'photos'                       # photos.py 的输出，像素化后的 96×96 PNG
SOUVENIRS = HERE.parent / 'src' / 'data' / 'room' / 'souvenirs.json'
PUBLIC_PHOTOS = HERE.parent / 'public' / 'room' / 'photos'

# ---- 可调参数 ----
Y_NEAR, Y_FAR = 80, 166     # 照片墙沿 y 的范围（窗户在 y 77 以内，左墙到 y 170 为止）
Z_TOP, Z_BOTTOM = 157, 57   # 下面留给第 4 阶段的矮书架
SMALL = 7                   # 填充照片画面边长
BIG = 10                    # 能点开的照片画面边长
CHIN_SMALL, CHIN_BIG = 3, 4  # 拍立得下边的白边
GAP = 2                     # 照片之间的空隙
HOLES = 0.14                # 中间随机空出来的比例，墙变宽了，照片数量别涨太多
TILT = 8                    # 最大歪斜角度（度）
LARGE = 96                  # 弹窗里的像素版边长
SEED = 31

# 串灯：挂钉的位置 (y, z) 和每一段下垂多少
NAILS = [(3, 165), (44, 163), (84, 165), (126, 162), (167, 161)]
SAGS = [7, 8, 18, 20]
LANTERN_STEP = 12           # 灯笼间距（沿 y）
LANTERN_R = (3.6, 4.3)      # 灯笼半径，大小交替
PLUG_Z = 4                  # 电线在最后一颗钉子（左墙尽头）垂到地上，插在踢脚线上方的插座里

ALBUM = (159, 64)           # 上锁相册的中心 (y, z)

# 第一批真照片放进来之前的样例：(id, 场景, 种子)
SAMPLES = [
    ('sample-sea', 'sea_dusk', 3),
    ('sample-mountains', 'mountains', 5),
    ('sample-forest', 'forest', 2),
    ('sample-town', 'night_town', 4),
    ('sample-field', 'field', 6),
    ('sample-snow', 'snow', 1),
    ('sample-beach', 'beach', 7),
    ('sample-flowers', 'flowers', 8),
]

PAPER = palette.pick('LINEN', 6)
PAPER_EDGE = palette.pick('LINEN', 4)
CABLE = palette.pick('SOOT', 3)


# ---- 平面贴图工具 ----

def _put(tex, key, c):
    if c is None:
        return
    old = tex.get(key)
    if c[3] == 255 or old is None:
        tex[key] = c
        return
    a = c[3] / 255
    if old[3] == 255:
        tex[key] = tuple(round(c[i] * a + old[i] * (1 - a)) for i in range(3)) + (255,)
    else:  # 两层半透明（比如影子叠影子），取更深的那个
        tex[key] = c if c[3] > old[3] else old


def _stamp(tex, img, cy, cz, angle, shadow=True):
    """把一张平面小图（观众视角：左到右、上到下）按 angle 度旋转，贴到墙上 (cy, cz) 为中心的位置。

    旋转在像素网格上用最近邻完成，所以缩小后的照片边缘依然干净。返回贴了哪些格子。
    """
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    r = math.ceil(math.hypot(img.w, img.h) / 2) + 1
    cells = {}
    for col in range(math.floor(cy) - r, math.floor(cy) + r + 1):
        for row in range(math.floor(cz) - r, math.floor(cz) + r + 1):
            px, py = -(col + 0.5 - cy), -(row + 0.5 - cz)   # 观众视角：x 向右（y 减小），y 向下
            sx = ca * px + sa * py + img.w / 2
            sy = -sa * px + ca * py + img.h / 2
            ix, iy = math.floor(sx), math.floor(sy)
            if 0 <= ix < img.w and 0 <= iy < img.h and img.px[iy][ix] is not None:
                cells[(col, row)] = img.px[iy][ix]
    if shadow:  # 主光从屏幕右上来，影子落在左下：y + 1，z - 1
        sh = palette.SHADOW + (80,)
        for (col, row) in cells:
            key = (col + 1, row - 1)
            if key not in cells:
                _put(tex, key, sh)
    for key, c in cells.items():
        _put(tex, key, c)
    return cells


def _polaroid(photo, chin, fix, seed):
    """照片加白边；fix 是 'tape' 或 'pin'。图的最上面多留两行给胶带。"""
    w, h = photo.w + 2, photo.h + 1 + chin
    img = Image(w, h + 2)
    for j in range(h):
        for i in range(w):
            edge = j == h - 1 or i == w - 1
            img.px[j + 2][i] = PAPER_EDGE + (255,) if edge else PAPER + (255,)
    for j in range(photo.h):
        for i in range(photo.w):
            img.px[j + 3][i + 1] = photo.px[j][i]
    mid = w // 2
    if fix == 'tape':
        tw = 4 if w < 11 else 5
        x0 = mid - tw // 2 + (1 if hash01(seed, 2, 0, SEED) > 0.5 else 0)
        for i in range(x0, x0 + tw):
            img.px[1][i] = palette.pick('LINEN', 5) + (190,)
            img.px[2][i] = palette.pick('LINEN', 4) + (255,)
    else:
        ramp = ('ROSE', 'SAGE', 'SKY_DAY', 'CLAY')[int(hash01(seed, 3, 0, SEED) * 4)]
        img.px[2][mid] = palette.pick(ramp, 4) + (255,)
        img.px[2][mid - 1] = palette.pick(ramp, 2) + (255,)
        img.px[1][mid] = palette.pick(ramp, 5) + (255,)
    return img


def _postcard(photo, seed):
    """横版明信片：细白边，右上角一张小邮票，图钉钉着。"""
    w, h = photo.w + 2, photo.h + 2
    img = Image(w, h + 1)
    for j in range(h):
        for i in range(w):
            img.px[j + 1][i] = PAPER + (255,)
    for j in range(photo.h):
        for i in range(photo.w):
            img.px[j + 2][i + 1] = photo.px[j][i]
    for j in range(2, 5):
        for i in range(w - 5, w - 2):
            img.px[j][i] = palette.pick('ROSE', 4 if (i + j) % 2 else 5) + (255,)
    img.px[1][w // 2] = palette.pick('SAGE', 4) + (255,)
    img.px[0][w // 2] = palette.pick('SAGE', 5) + (255,)
    return img


def _shrink(img, w, h):
    """96×96 像素版缩成墙上的小图：按格子取平均色，再落回色板。"""
    out = Image(w, h)
    for j in range(h):
        for i in range(w):
            x0, x1 = i * img.w / w, (i + 1) * img.w / w
            y0, y1 = j * img.h / h, (j + 1) * img.h / h
            acc, n = [0, 0, 0], 0
            for y in range(math.floor(y0), math.ceil(y1)):
                for x in range(math.floor(x0), math.ceil(x1)):
                    c = img.px[y][x]
                    acc = [acc[k] + c[k] for k in range(3)]
                    n += 1
            out.px[j][i] = palette.nearest([a / n for a in acc]) + (255,)
    return out


def _to_sprite(name, tex, z_bias, meta=None, layer='wall'):
    img, anchor = on_left_wall(tex)
    return Sprite(name, img, anchor, layer=layer, z_bias=z_bias, meta=meta)


# ---- 照片从哪来 ----

def _featured():
    """能点开的照片：pixel/photos/ 里有真照片就用真照片，没有就用样例。返回 [(id, 96 版, 墙上小图)]。"""
    real = sorted(PHOTOS_DIR.glob('*.png')) if PHOTOS_DIR.exists() else []
    if real:
        out = []
        for p in real:
            big = load(p)
            if (big.w, big.h) != (LARGE, LARGE):
                raise ValueError(f'{p}: expected {LARGE}x{LARGE}, run pixel/photos.py again')
            out.append((p.stem, big, _shrink(big, BIG, BIG)))
        return out
    return [(pid, scene(kind, LARGE, LARGE, seed), scene(kind, BIG, BIG, seed)) for pid, kind, seed in SAMPLES]


def _souvenirs():
    if not SOUVENIRS.exists():
        return []
    return json.loads(SOUVENIRS.read_text())


# ---- 排版 ----

def _slots():
    """按行从上往下排小照片的位置，像 Max 的墙那样大致成行、每张轻微错开。返回 [(y 中心, z 中心, 列号, 行号)]。"""
    fw, fh = SMALL + 2, SMALL + 1 + CHIN_SMALL
    pitch_s, pitch_z = fw + GAP, fh + GAP
    width = Y_FAR - Y_NEAR
    cols = int((width + GAP) // pitch_s)
    rows = int((Z_TOP - Z_BOTTOM + GAP) // pitch_z)
    pad = (width - (cols * pitch_s - GAP)) / 2
    out = []
    for r in range(rows):
        for c in range(cols):
            h = hash01(c, r, 0, SEED)
            edge = c in (0, cols - 1) or r in (0, rows - 1)
            if edge and h < 0.22:  # 边缘参差一点
                continue
            if not edge and hash01(c, r, 3, SEED) < HOLES:  # 中间偶尔空一格
                continue
            s = pad + c * pitch_s + fw / 2 + round((hash01(c, r, 1, SEED) - 0.5) * 2)
            z = Z_TOP - r * pitch_z - fh / 2 + round((hash01(c, r, 2, SEED) - 0.5) * 2)
            y = Y_FAR - s
            if abs(y - ALBUM[0]) < 9 and abs(z - ALBUM[1]) < 9:  # 给相册让位
                continue
            out.append((y, z, c, r))
    return out


def _pick_featured(slots, n):
    """从所有位置里挑 n 个分散开的给能点开的照片。"""
    order = sorted(range(len(slots)), key=lambda k: hash01(slots[k][2], slots[k][3], 5, SEED))
    chosen = []
    for min_d in (16, 12, 8, 0):
        for k in order:
            if len(chosen) >= n:
                break
            if k in chosen:
                continue
            y, z = slots[k][:2]
            if all(math.hypot(y - slots[o][0], z - slots[o][1]) >= min_d for o in chosen):
                chosen.append(k)
    return chosen


# ---- 串灯 ----

def _cable_z(y):
    for (y0, z0), (y1, z1), sag in zip(NAILS, NAILS[1:], SAGS):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t - sag * 4 * t * (1 - t)
    return None


def _string(tex, lanterns):
    # 电线：每一格 y 一个点，陡的地方把上下补齐
    prev = None
    for col in range(NAILS[0][0], NAILS[-1][0]):
        z = math.floor(_cable_z(col + 0.5))
        lo, hi = (z, z) if prev is None else (min(z, prev + 1), max(z, prev - 1))
        for row in range(lo, hi + 1):
            _put(tex, (col, row), CABLE + (255,))
        prev = z
    for y, z in NAILS:
        _put(tex, (y, z), palette.pick('GRAY', 5) + (255,))
    # 最后一颗钉子往下垂到插座
    y_end, z_end = NAILS[-1]
    for row in range(PLUG_Z + 3, z_end):
        _put(tex, (y_end + 1, row), CABLE + (255,))
    for col in range(y_end - 1, y_end + 3):
        for row in range(PLUG_Z, PLUG_Z + 3):
            _put(tex, (col, row), palette.pick('LINEN', 5 if row == PLUG_Z + 2 else 4) + (255,))
    _put(tex, (y_end + 1, PLUG_Z + 1), palette.pick('GRAY', 3) + (255,))
    # 每个灯笼一小截吊线
    for y, zc, r in lanterns:
        col = math.floor(y)
        for row in range(math.floor(zc + r), math.floor(_cable_z(col + 0.5)) + 1):
            _put(tex, (col, row), CABLE + (255,))


def _lantern_positions():
    out = []
    k = 0
    y = NAILS[0][0] + 6
    while y < NAILS[-1][0] - 3:
        if all(abs(y - ny) > 3 for ny, _ in NAILS):
            r = LANTERN_R[k % 2]
            out.append((y + 0.5, _cable_z(y + 0.5) - 2 - r, r))
            k += 1
        y += LANTERN_STEP
    return out


def _lantern_sprite(lanterns):
    """纸灯笼直接在屏幕上画（圆在等距下还是圆）：中间最亮，边上偏橙，两道竹篾。"""
    centers = [iso.to_screen(0, y, z) for y, z, _ in lanterns]
    pad = max(LANTERN_R) + 2
    umin = math.floor(min(u for u, _ in centers) - pad)
    vmin = math.floor(min(v for _, v in centers) - pad)
    umax = math.ceil(max(u for u, _ in centers) + pad)
    vmax = math.ceil(max(v for _, v in centers) + pad)

    def px(u, v, i, j):
        for (cu, cv), (_, _, r) in zip(centers, lanterns):
            du, dv = u - cu, v - cv
            d2 = (du * du + dv * dv) / (r * r)
            if d2 > 1:
                continue
            if dv < -r + 0.9 and abs(du) < 1:  # 顶上的小盖
                return palette.pick('WOOD', 2) + (255,)
            lv = 6.4 - 3.2 * d2 + (du + dv) * -0.12
            if abs(abs(dv) - r * 0.45) < 0.5 and d2 < 0.8:  # 竹篾
                lv -= 0.9
            return palette.pick('LANTERN', dither(lv, i, j, 0.6)) + (255,)
        return None

    img = paint(umin, vmin, umax - umin, vmax - vmin, px)
    return Sprite('lights', img, (-umin, -vmin), layer='emissive',
                  meta={'points': {'lanterns': centers}})


# ---- 相册 ----

def _album():
    """深玫瑰色布面小相册，挂在钉子上，右边一把小金锁。"""
    w, h = 9, 7
    img = Image(w, h + 4)
    for j in range(h):
        for i in range(w):
            if i < 2:
                c = palette.pick('WOOD', 2 if i == 0 else 3)
            elif j == h - 1:
                c = palette.pick('ROSE', 1)
            else:
                c = palette.pick('ROSE', 2 + (1 if j == 0 else 0))
            img.px[j + 4][i] = c + (255,)
    for j in range(2, 5):  # 锁扣
        img.px[j + 4][w - 1] = palette.pick('OAK', 6 if j == 3 else 5) + (255,)
    img.px[3 + 4][w - 2] = palette.pick('OAK', 4) + (255,)
    for i in range(2, w - 2):  # 封面上的一道烫金线
        img.px[5][i] = palette.pick('ROSE', 4) + (255,)
    # 挂绳：从钉子斜着连到两个上角
    mid = w // 2
    img.px[0][mid] = palette.pick('GRAY', 5) + (255,)
    for k in range(1, 4):
        img.px[k][mid - k] = palette.pick('LINEN', 3) + (255,)
        img.px[k][mid + k] = palette.pick('LINEN', 3) + (255,)
    tex = {}
    _stamp(tex, img, ALBUM[0], ALBUM[1], 0)
    return _to_sprite('album', tex, 4)


def build():
    PUBLIC_PHOTOS.mkdir(parents=True, exist_ok=True)
    for old in PUBLIC_PHOTOS.glob('*.png'):
        old.unlink()

    slots = _slots()
    featured = _featured()
    chosen = _pick_featured(slots, len(featured))
    out = []

    filler = {}
    for k, (y, z, c, r) in enumerate(slots):
        if k in chosen:
            continue
        kind = ('sea_dusk', 'mountains', 'forest', 'night_town', 'field', 'snow', 'beach', 'flowers')[
            int(hash01(c, r, 7, SEED) * 8)]
        seed = int(hash01(c, r, 8, SEED) * 1000)
        fix = 'tape' if hash01(c, r, 9, SEED) > 0.35 else 'pin'
        img = _polaroid(scene(kind, SMALL, SMALL, seed), CHIN_SMALL, fix, k)
        _stamp(filler, img, y, z + 1, (hash01(c, r, 10, SEED) - 0.5) * 2 * TILT)
    out.append(_to_sprite('photowall', filler, 1))

    for (pid, big, small), k in zip(featured, chosen):
        y, z, c, r = slots[k]
        tex = {}
        fix = 'tape' if hash01(c, r, 9, SEED) > 0.5 else 'pin'
        _stamp(tex, _polaroid(small, CHIN_BIG, fix, k), y, z + 1, (hash01(c, r, 10, SEED) - 0.5) * 1.5 * TILT)
        big.save(PUBLIC_PHOTOS / f'{pid}.png')
        out.append(_to_sprite(f'photo_{pid}', tex, 3, {'photo': pid}))

    # 纪念品明信片：沿照片墙靠窗的一侧往下排，压在照片上面
    for n, s in enumerate(_souvenirs()):
        sid = s['id']
        if not re.fullmatch(r'[a-z0-9-]+', sid) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', s.get('date', '')):
            raise ValueError(f'{SOUVENIRS}: bad souvenir {s!r}; id must be a-z0-9-, date YYYY-MM-DD')
        kind, seed = s.get('scene', 'sea_dusk'), int(s.get('seed', n))
        tex = {}
        y = Y_NEAR + 6 + (n % 2) * 4
        z = Z_TOP - 22 - n * 16
        _stamp(tex, _postcard(scene(kind, 12, 8, seed), n), y, z, (hash01(n, 0, 11, SEED) - 0.5) * 2 * TILT)
        scene(kind, LARGE, LARGE * 2 // 3, seed).save(PUBLIC_PHOTOS / f'postcard-{sid}.png')
        out.append(_to_sprite(f'postcard_{sid}', tex, 4, {'souvenir': sid, 'date': s['date']}))

    out.append(_album())

    lanterns = _lantern_positions()
    string = {}
    _string(string, lanterns)
    out.append(_to_sprite('photowall_string', string, 5))
    out.append(_lantern_sprite(lanterns))
    return out
