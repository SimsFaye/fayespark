"""Faye 的像素小人：《冒险岛》式的 2 头身，侧 45 度朝右站着，眨眼。

- 头占身高一半：圆脸，眼睛长在脸的下半部，有眼白、眼珠和高光，上眼线微微拱起，没有鼻子，小嘴。闭眼是一道往下弯的弧线。
- 头发量多，带一圈顶光；刘海从左上分开，几大绺往右下扫，右边一直垂到脸颊；左边一缕贴着脸，盖住耳朵；
  短的侧马尾从左上垂到左肩上方，发尾微微往里扣。出处是 ~/Desktop/fayespark_idea/portrait_sm.png（星星发夹也来自那里）。
- 衣服是毛巾料的居家睡裙：暖白、毛绒、罗纹的领口袖口和裙摆，上面有棕色小熊、酒红色的字母和碎点。
- 四肢是圆柱，靠 lib/figure.py 按法线打光。

`python3 pixel/faye_styles.py` 输出睁眼、闭眼和原大的预览图。
本地坐标：原点在两脚中间的地面。
"""

import math

from lib import palette
from lib.figure import Figure, capsule, chain, ellipse, poly, stamp
from lib.png import Image
from lib.shade import boucle
from lib.sprite import Sprite, sheet

W, H = 48, 64
ANCHOR = (26, 63)
BLINK_FRAMES = 20     # 一个循环 3 秒，倒数第 2 帧闭眼
FRAME_MS = 150
SEED = 7

P = palette.pick
MATS = {
    'hair': ('HAIR', 1.2, 3.4, 0, 0, 0.5),
    'skin': ('SKIN', 3, 6, 1, 2, 0.4),
    'neck': ('SKIN', 2.2, 4, 1, 1, 0.4),
    'towel': ('FLUFF', 3, 6, 0, 1, 0.5),
    'sleeve': ('FLUFF', 2.6, 5.5, 0, 1, 0.5),
    'slipper': ('OAK', 3, 5.6, 1, 2, 0.5),
}
COLORS = {
    'l': P('HAIR', 0), 'e': P('WOOD', 0), 'i': P('WOOD', 2), 'I': P('WOOD', 4), 'w': P('FLUFF', 6),
    'W': P('LINEN', 6), 'L': P('SKIN', 1),
    'm': P('ROSE', 1), 'M': P('ROSE', 3), 'p': P('ROSE', 5), 'B': P('WOOD', 1),
    'y': P('LANTERN', 4), 'Y': P('LANTERN', 6),
    'b': P('FLUFF', 0), 'h': P('FLUFF', 1), 'n': P('WOOD', 0),   # 小熊
    'r': P('ROSE', 1), 'R': P('ROSE', 3),                         # 酒红的字母和碎点
}
STAR = ['..y..', 'yyYyy', '.yYy.', '.y.y.']
BEAR = ['bb.bb', 'bbbbb', 'bnbnb', '.bhb.', 'bbbbb', '.bbb.', '.b.b.']   # 圆耳朵、眼睛、浅色口鼻、举着手的身子、腿
# 像字母的一排酒红色块（裙子上的 GELATO PIQUE，这个尺寸只能做到“像字”）
LETTERS = ['rrr.r...rrr.rrr.r.r.rrr',
           'r...r...r.r..r..r.r.r..',
           'rr..r...rrr..r..r.r.rr.',
           'rrr.rrr.r.r..r..rrr.rrr']

# 近眼（左边，7 宽）和远眼（右边，透视变窄）。上眼线中间高、两头往下收，微微拱起；两只眼都往右看，眼珠偏右。
# l 睫毛  W 眼白  e 眼珠外圈  i/I 眼珠  w 高光  L 下眼睑
NEAR_EYE = ['.lllll.', 'lWeeeel', '.WewieW', '.WeiIeW', '.WeIIeW', '..LLLL.']
FAR_EYE = ['.llll.', 'lWeeel', '.Wewe.', '.WeIe.', '.WIIe.', '..LL..']
# 闭眼：往下弯的弧线
NEAR_SHUT = ['ll...ll', '..lll..']
FAR_SHUT = ['l...l', '.lll.']
MOUTH = ['m.m', '.M.']
# 眉毛（深棕）：外端（左）稍低。只画在露出来的皮肤上，被刘海挡住的那半边自然不出现
BROW = ['.BBBB', 'B....']

SKULL = (26, 17, 15.5, 14.5)
FACE = (28, 20.5, 10.5, 9.8)
# 马尾：从左上的发根往左下垂，到肩膀上方发尾微微往里扣
TAIL = ([(13, 9), (9.5, 12), (7.6, 17.5), (7.4, 23), (8.2, 27.5), (10, 30.2), (12.4, 31)],
        [3.4, 4.0, 3.8, 3.2, 2.6, 1.8, 0.9])
STAR_AT = (9, 6)
HEM = 57.5
# 刘海（相对头顶圆心）：上沿贴着头，下沿从右往左是几大绺，每绺的尖往右下扫；分缝在左上，那里露出额头
BANGS_TOP = [(-14.5, -2), (-13, -8), (-9, -12.5), (-3, -14.8), (4, -14.6), (10, -12), (14, -7.5), (15.6, -2),
             (16, 4), (15, 9.5), (13.6, 6.5), (13, 3.5)]   # 上沿，加上右边垂到脸颊的一绺
BANGS_LEFT = [(-5.4, -5.2), (-7.4, -7.6), (-9.4, -7), (-11.6, -4.4), (-12.8, 0)]   # 分缝和左边鬓角


def _bang_tips():
    """下沿：沿一条从右下到左上的斜线排几绺，每绺从左上的根缓缓往右下长、尖端再陡地收回去。"""
    out = []
    for x in (10.6, 7.8, 5.0, 2.2, -0.6, -3.4):
        y = 4.6 - (10.6 - x) * 0.49
        out += [(x, y), (x - 2.4, y - 2.8)]
    return out


BANGS = BANGS_TOP + _bang_tips() + BANGS_LEFT
BANGS_PART = (-7, -16)


def _hash(i, j, k=0):
    return ((i * 73856093) ^ (j * 19349663) ^ ((SEED + k) * 83492791)) % 1000 / 1000


def _hair_ring(skull):
    """头顶那圈光：以头顶为圆心的一圈锯齿状亮带，朝光的右上段最亮。"""
    cx, cy, rx, ry = skull

    def lift(i, j):
        dx, dy = (i + 0.5 - cx) / rx, (j + 0.5 - cy) / ry
        r, a = math.hypot(dx, dy), math.atan2(dy, dx)
        zig = 0.07 * abs(((a * 10 / math.pi) % 2) - 1)
        if dy < 0.1 and 0.56 + zig < r < 0.8 + zig:
            return 3.2 if -2.3 < a < -0.4 else 1.8
        return 0.0
    return lift


def draw(closed=False):
    fig = Figure(W, H, MATS)
    skull, face, hem = SKULL, FACE, HEM
    ring = _hair_ring(skull)
    tex = boucle(W, H, SEED)

    def skull_shader(i, j, v, n, s):
        a, r = s
        if math.sin(a * 23 + r * 5) > 0.85:
            v -= 1  # 从头顶散开的发丝
        return v + ring(i, j)

    def bangs_shader(i, j, v, n, s):
        if math.sin(s[0] * 34) > 0.8:
            v -= 1
        return v + ring(i, j)

    def tail_shader(i, j, v, n, s):
        t, q = s
        if math.sin(q * 5 + t * 9) > 0.85:
            v -= 1
        if abs(q + 0.15) < 0.3:
            v += 1.6  # 发束中间一道光泽，让卷看得出来
        return v

    def towel(i, j, v, n, s):
        v += tex.get((i, j), 0) * 0.6
        if j >= hem - 2.5 and i % 2:
            v -= 0.9  # 裙摆的罗纹
        return v

    def sleeve(i, j, v, n, s):
        v += tex.get((i, j), 0) * 0.6
        if s[0] > 0.78 and i % 2:
            v -= 0.9  # 袖口的罗纹
        return v

    # 后面的头发、远侧的胳膊和腿（被裙子压住）
    fig.add('skull', 'hair', ellipse(*skull), skull_shader)
    fig.add('neck', 'neck', capsule(27, 28, 27, 33.5, 2.4))
    fig.add('farhand', 'skin', ellipse(38.2, 47.3, 2, 2.3))
    fig.add('farsleeve', 'sleeve', capsule(34.5, 34.5, 37.8, 45, 3.0, 2.6), sleeve)
    top = hem - 1.5
    fig.add('leg.l', 'skin', capsule(22.5, top, 22.5, 60.5, 2.4, 2.1))
    fig.add('leg.r', 'skin', capsule(29.5, top, 29.8, 60.5, 2.3, 2.0))
    fig.add('slipper.l', 'slipper', ellipse(21.8, 61.6, 3.8, 2.2))
    fig.add('slipper.r', 'slipper', ellipse(30.6, 61.6, 3.6, 2.1))

    # 睡裙：A 字形，领口收在脖子下面
    fig.add('dress', 'towel', poly([(21, 32), (33, 32), (36.5, 36), (39.5 + (hem - 55.5) * 0.15, hem),
                                    (12.5 - (hem - 55.5) * 0.15, hem), (16.5, 36)], round_=3), towel)
    fig.add('hand', 'skin', ellipse(14, 47.7, 2.2, 2.4))
    fig.add('sleeve', 'sleeve', capsule(18.2, 34.5, 14.6, 45.3, 3.3, 2.9), sleeve)
    # 裙摆的毛边：最下面一行隔两列缺一格
    fig.cut(lambda i, j: j == int(hem) - 1 + (hem % 1 > 0.5) and fig.part_at(i, j) == 'dress' and (i // 2) % 2)

    # 脸：圆脸，下半边再垫一个椭圆让脸颊鼓一点。耳朵不画，被左边那缕头发盖住
    fcx, fcy, frx, fry = face
    fig.add('face.a', 'skin', ellipse(*face))
    fig.add('face.b', 'skin', ellipse(fcx + 0.8, fcy + 4, 8.6, 6.3))

    sx, sy = skull[:2]
    fig.add('bangs', 'hair', poly([(sx + x, sy + y) for x, y in BANGS], round_=2.2,
                                  origin=(sx + BANGS_PART[0], sy + BANGS_PART[1])), bangs_shader)
    fig.add('lock', 'hair', chain([(fcx - 8, fcy - 7), (fcx - 9.6, fcy - 1), (fcx - 9.4, fcy + 5), (fcx - 7.6, fcy + 8.5)],
                                  [2.0, 2.6, 2.2, 1.0]), tail_shader)
    fig.add('tail', 'hair', chain(*TAIL), tail_shader)

    img = fig.render()

    # 裙子上的图案：只印在裙子和袖子的内部
    def on_cloth(x, y):
        c = fig.cells.get((x, y))
        return c and c[1] in ('towel', 'sleeve') and fig.levels[(x, y)] > MATS['towel'][3] + 1

    def speckles(y0, y1, rate, k=0):
        for j in range(y0, y1):
            for i in range(W):
                h = _hash(i, j, k)
                if h < rate and on_cloth(i, j):
                    img.px[j][i] = COLORS['r' if h < rate * 0.6 else 'R'] + (255,)

    speckles(36, 38, 0.08)
    stamp(img, LETTERS, 15, 39, COLORS, on_cloth)
    for x in (18, 27):
        stamp(img, BEAR, x, 45, COLORS, on_cloth)
    speckles(52, 55, 0.07, 1)

    # 五官：眼睛在脸的下半部，远眼靠右、窄一点；没有鼻子
    ex, ey = round(fcx - 8), round(fcy)
    fx = round(fcx + 3)
    if closed:
        stamp(img, NEAR_SHUT, ex, ey + 2, COLORS)
        stamp(img, FAR_SHUT, fx, ey + 2, COLORS)
    else:
        stamp(img, NEAR_EYE, ex, ey, COLORS)
        stamp(img, FAR_EYE, fx, ey, COLORS)
    def on_face(x, y):
        part = fig.part_at(x, y)
        return part and part.startswith('face')
    stamp(img, BROW, ex, ey - 3, COLORS, on_face)
    stamp(img, BROW, fx, ey - 3, COLORS, on_face)
    blush_y = ey + len(NEAR_EYE)
    stamp(img, ['pp'], ex + 1, blush_y, COLORS)
    stamp(img, ['pp'], fx + 2, blush_y, COLORS)
    stamp(img, MOUTH, round(fcx + 0.5), blush_y + 1, COLORS)
    stamp(img, STAR, *STAR_AT, COLORS)
    return img


def _shadow():
    w, h = 22, 6
    img = Image(w, h)
    for j in range(h):
        for i in range(w):
            dx, dy = (i + 0.5 - w / 2) / (w / 2), (j + 0.5 - h / 2) / (h / 2)
            if dx * dx + dy * dy <= 1:
                img.px[j][i] = palette.SHADOW + (90,)
    return img, (w // 2, h // 2)


def build():
    open_, shut = draw(), draw(closed=True)
    frames = [open_] * BLINK_FRAMES
    frames[-2] = shut
    sh, sh_anchor = _shadow()
    return [
        Sprite('faye', sheet(frames), ANCHOR, frames=BLINK_FRAMES, frame_ms=FRAME_MS),
        Sprite('faye_shadow', sh, sh_anchor, layer='shadow'),
    ]
