"""Faye 的像素小人：《冒险岛》式的 2 头身，侧 45 度朝右。四个动作，每个动作一张 sprite sheet，前端按时段挑一个显示。

- 头占身高一半：圆脸，眼睛长在脸的下半部，有眼白、眼珠和高光，上眼线微微拱起，没有鼻子，小嘴。闭眼是一道往下弯的弧线。
- 头发量多，带一圈顶光；刘海从左上分开，几大绺往右下扫，右边一直垂到脸颊；左边一缕贴着脸，盖住耳朵；
  短的侧马尾从左上垂到左肩上方，发尾微微往里扣。出处是 ~/Desktop/fayespark_idea/portrait_sm.png（星星发夹也来自那里）。
- 衣服是毛巾料的居家睡裙：暖白、毛绒、罗纹的领口袖口和裙摆，上面有棕色小熊、酒红色的字母和碎点。
- 四肢是圆柱，靠 lib/figure.py 按法线打光。

动作（ACTIONS）：
- stand  站在地毯边上眨眼
- warm   站在壁炉前，两只手伸向炉火，轻轻搓手
- read   窝在沙发里低头看书，偶尔翻一页
- sleep  在沙发里盖着毯子睡着，头歪向一边，冒 Zzz（这时沙发扶手上的毯子藏起来）

坐进沙发的两个动作和沙发共用一个落地点，靠近观众的那只扶手按沙发的渲染结果挡住她。
`python3 pixel/faye_styles.py` 输出每个动作的放大预览。
本地坐标：站着的动作原点在两脚中间的地面；坐着的动作原点是沙发的原点。
"""

import math

from lib import iso, palette
from lib.figure import Figure, capsule, chain, ellipse, poly, stamp
from lib.png import Image
from lib.shade import boucle
from lib.sprite import Sprite, sheet

W, H = 48, 64
ANCHOR = (26, 63)
SEED = 7

P = palette.pick
MATS = {
    'hair': ('HAIR', 1.2, 3.4, 0, 0, 0.5),
    'skin': ('SKIN', 3, 6, 1, 2, 0.4),
    'neck': ('SKIN', 2.2, 4, 1, 1, 0.4),
    'towel': ('FLUFF', 3, 6, 0, 1, 0.5),
    'sleeve': ('FLUFF', 2.6, 5.5, 0, 1, 0.5),
    'slipper': ('OAK', 3, 5.6, 1, 2, 0.5),
    'cover': ('ROSE', 1.6, 4.4, 0, 1, 0.4),
    'pages': ('LINEN', 3.6, 6, 1, 2, 0.3),
    'blanket': ('SAGE', 1.6, 4.8, 0, 1, 0.4),
}
COLORS = {
    'l': P('HAIR', 0), 'e': P('WOOD', 0), 'i': P('WOOD', 2), 'I': P('WOOD', 4), 'w': P('FLUFF', 6),
    'W': P('LINEN', 6), 'L': P('SKIN', 1),
    'm': P('ROSE', 1), 'M': P('ROSE', 3), 'p': P('ROSE', 5), 'B': P('WOOD', 1),
    'y': P('LANTERN', 4), 'Y': P('LANTERN', 6),
    'b': P('FLUFF', 0), 'h': P('FLUFF', 1), 'n': P('WOOD', 0),   # 小熊
    'r': P('ROSE', 1), 'R': P('ROSE', 3),                         # 酒红的字母和碎点
    'z': P('LINEN', 6), 'o': P('HAIR', 1),                        # Zzz 和它的描边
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
EYES = {
    'open': (['.lllll.', 'lWeeeel', '.WewieW', '.WeiIeW', '.WeIIeW', '..LLLL.'],
             ['.llll.', 'lWeeel', '.Wewe.', '.WeIe.', '.WIIe.', '..LL..'], 0),
    # 闭眼：往下弯的弧线
    'shut': (['ll...ll', '..lll..'], ['l...l', '.lll.'], 2),
    # 低头看书：上眼皮垂下来盖住一半，眼珠往下看
    'down': (['.lllll.', 'lleeeel', '.WeIIeW', '..LLLL.'], ['.llll.', 'lleeel', '.WIIe.', '..LL..'], 2),
}
MOUTHS = {'smile': ['m.m', '.M.'], 'sleep': ['.m.', '...']}
# 眉毛（深棕）：外端（左）稍低。只画在露出来的皮肤上，被刘海挡住的那半边自然不出现
BROW = ['.BBBB', 'B....']
ZED = (['zzzz', '..z.', '.z..', 'zzzz'], ['zzzzz', '...z.', '..z..', '.z...', 'zzzzz'])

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

# ---- 坐进沙发 ----
SEAT_W, SEAT_H = 64, 72     # 坐着的画布：比站着的宽（腿往前伸），上面多留 8 行给 Zzz
SEAT_TOP = 8
HIP = (24, 47)              # 站着那张画布里的屁股位置
HIP_WORLD = (-6, 0, 29)     # 屁股在沙发本地坐标里的位置（坐垫顶面，靠后）
NEAR_ARM = ('arm_left', 'roll_left')   # 靠近观众的那只扶手，挡在她前面

# 动作：落地点、帧数、帧时长
ACTIONS = {
    'stand': dict(pos=(60, 128), frames=20, ms=150),
    'warm': dict(pos=(76, 44), frames=16, ms=150),
    'read': dict(pos=(32, 90), frames=24, ms=250),
    'sleep': dict(pos=(32, 90), frames=8, ms=500),
}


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


def _move(pt, o):
    return (pt[0] + o[0], pt[1] + o[1])


class _Head:
    """头的几个零件。o 是整个头的平移（睡着时头歪下去一点）。"""

    def __init__(self, o=(0, 0)):
        self.o = o
        self.skull = (SKULL[0] + o[0], SKULL[1] + o[1]) + SKULL[2:]
        self.face = (FACE[0] + o[0], FACE[1] + o[1]) + FACE[2:]
        self.ring = _hair_ring(self.skull)

    def back(self, fig):
        ring = self.ring

        def skull_shader(i, j, v, n, s):
            a, r = s
            if math.sin(a * 23 + r * 5) > 0.85:
                v -= 1  # 从头顶散开的发丝
            return v + ring(i, j)
        fig.add('skull', 'hair', ellipse(*self.skull), skull_shader)

    def front(self, fig):
        ring = self.ring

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

        # 脸：圆脸，下半边再垫一个椭圆让脸颊鼓一点。耳朵不画，被左边那缕头发盖住
        fcx, fcy, frx, fry = self.face
        fig.add('face.a', 'skin', ellipse(*self.face))
        fig.add('face.b', 'skin', ellipse(fcx + 0.8, fcy + 4, 8.6, 6.3))
        sx, sy = self.skull[:2]
        fig.add('bangs', 'hair', poly([(sx + x, sy + y) for x, y in BANGS], round_=2.2,
                                      origin=(sx + BANGS_PART[0], sy + BANGS_PART[1])), bangs_shader)
        fig.add('lock', 'hair', chain([(fcx - 8, fcy - 7), (fcx - 9.6, fcy - 1), (fcx - 9.4, fcy + 5), (fcx - 7.6, fcy + 8.5)],
                                      [2.0, 2.6, 2.2, 1.0]), tail_shader)
        fig.add('tail', 'hair', chain([_move(p, self.o) for p in TAIL[0]], TAIL[1]), tail_shader)

    def features(self, img, fig, eyes='open', mouth='smile'):
        """五官：眼睛在脸的下半部，远眼靠右、窄一点；没有鼻子。"""
        fcx, fcy = self.face[:2]
        ex, ey = round(fcx - 8), round(fcy)
        fx = round(fcx + 3)
        near, far, dy = EYES[eyes]
        stamp(img, near, ex, ey + dy, COLORS)
        stamp(img, far, fx, ey + dy, COLORS)

        def on_face(x, y):
            part = fig.part_at(x, y)
            return part and part.startswith('face')
        stamp(img, BROW, ex, ey - 3, COLORS, on_face)
        stamp(img, BROW, fx, ey - 3, COLORS, on_face)
        blush_y = ey + len(EYES['open'][0])
        stamp(img, ['pp'], ex + 1, blush_y, COLORS)
        stamp(img, ['pp'], fx + 2, blush_y, COLORS)
        stamp(img, MOUTHS[mouth], round(fcx + 0.5), blush_y + 1, COLORS)
        stamp(img, STAR, STAR_AT[0] + self.o[0], STAR_AT[1] + self.o[1], COLORS)


def _cloth(tex, hem=None):
    """毛巾料的着色：毛绒纹理，hem 以下是罗纹。"""
    def towel(i, j, v, n, s):
        v += tex.get((i, j), 0) * 0.6
        if hem is not None and j >= hem - 2.5 and i % 2:
            v -= 0.9
        return v
    return towel


def _sleeve_shader(tex):
    def sleeve(i, j, v, n, s):
        v += tex.get((i, j), 0) * 0.6
        if s[0] > 0.78 and i % 2:
            v -= 0.9  # 袖口的罗纹
        return v
    return sleeve


def _pattern(img, fig, letters_at, bears_at, rows):
    """裙子上的图案：只印在裙子和袖子的内部。rows = (上面一排碎点, 下面一排碎点) 的起止行。"""
    def on_cloth(x, y):
        c = fig.cells.get((x, y))
        return c and c[1] in ('towel', 'sleeve') and fig.levels[(x, y)] > MATS['towel'][3] + 1

    def speckles(y0, y1, rate, k=0):
        for j in range(y0, y1):
            for i in range(fig.w):
                h = _hash(i, j, k)
                if h < rate and on_cloth(i, j):
                    img.px[j][i] = COLORS['r' if h < rate * 0.6 else 'R'] + (255,)

    speckles(*rows[0], 0.08)
    if letters_at:
        stamp(img, LETTERS, *letters_at, COLORS, on_cloth)
    for x, y in bears_at:
        stamp(img, BEAR, x, y, COLORS, on_cloth)
    speckles(*rows[1], 0.07, 1)


def _standing(arms='down', eyes='open'):
    """站着。arms: 'down' 垂在身边；'warm0' / 'warm1' 两只手往前伸向炉火（两帧轻轻搓手）。"""
    fig = Figure(W, H, MATS)
    head = _Head()
    hem = HEM
    tex = boucle(W, H, SEED)
    sleeve = _sleeve_shader(tex)

    # 后面的头发、远侧的胳膊和腿（被裙子压住）
    head.back(fig)
    fig.add('neck', 'neck', capsule(27, 28, 27, 33.5, 2.4))
    if arms == 'down':
        fig.add('farhand', 'skin', ellipse(38.2, 47.3, 2, 2.3))
        fig.add('farsleeve', 'sleeve', capsule(34.5, 34.5, 37.8, 45, 3.0, 2.6), sleeve)
    top = hem - 1.5
    fig.add('leg.l', 'skin', capsule(22.5, top, 22.5, 60.5, 2.4, 2.1))
    fig.add('leg.r', 'skin', capsule(29.5, top, 29.8, 60.5, 2.3, 2.0))
    fig.add('slipper.l', 'slipper', ellipse(21.8, 61.6, 3.8, 2.2))
    fig.add('slipper.r', 'slipper', ellipse(30.6, 61.6, 3.6, 2.1))

    # 睡裙：A 字形，领口收在脖子下面
    fig.add('dress', 'towel', poly([(21, 32), (33, 32), (36.5, 36), (39.5 + (hem - 55.5) * 0.15, hem),
                                    (12.5 - (hem - 55.5) * 0.15, hem), (16.5, 36)], round_=3), _cloth(tex, hem))
    if arms == 'down':
        fig.add('hand', 'skin', ellipse(14, 47.7, 2.2, 2.4))
        fig.add('sleeve', 'sleeve', capsule(18.2, 34.5, 14.6, 45.3, 3.3, 2.9), sleeve)
    else:
        # 烤火：两只胳膊往右前方平伸，手心朝着火；搓手时两只手一上一下错开一点
        k = 1 if arms == 'warm1' else 0
        fig.add('farsleeve', 'sleeve', chain([(33.5, 35), (38, 39.5), (41, 40.5 - k)], [2.9, 2.7, 2.4]), sleeve)
        fig.add('farhand', 'skin', ellipse(43.4, 40.6 - k, 2.1, 2.3))
        fig.add('sleeve', 'sleeve', chain([(19, 35), (25, 42), (36.5, 42.5 + k * 0.6)], [3.3, 3.0, 2.7]), sleeve)
        fig.add('hand', 'skin', ellipse(39.4, 42.2 + k * 0.6, 2.3, 2.4))
    # 裙摆的毛边：最下面一行隔两列缺一格
    fig.cut(lambda i, j: j == int(hem) - 1 + (hem % 1 > 0.5) and fig.part_at(i, j) == 'dress' and (i // 2) % 2)
    head.front(fig)

    img = fig.render()
    _pattern(img, fig, (15, 39), [(18, 45), (27, 45)], ((36, 38), (52, 55)))
    head.features(img, fig, eyes)
    return img


def _seated(action, k=0, eyes=None):
    """坐在沙发里，腿沿坐垫往前伸。action 'read'：双手捧书，k=1 是翻页那帧；'sleep'：盖着毯子，k=1 吸气时毯子鼓起一点。

    返回站着那么大的画布（W 加宽到 SEAT_W，高度还是 H），由 _in_chair 放进带 Zzz 余量的大画布。
    """
    fig = Figure(SEAT_W, H, MATS)
    head = _Head((2, 3) if action == 'sleep' else (0, 1))
    tex = boucle(SEAT_W, H, SEED)
    sleeve = _sleeve_shader(tex)
    hx, hy = HIP

    head.back(fig)
    fig.add('neck', 'neck', capsule(27, 29, 27, 34, 2.4))
    # 腿：大腿被裙子盖住，小腿和拖鞋从膝盖往右下伸出来，一前一后错开
    fig.add('leg.r', 'skin', capsule(40, 51.5, 46.5, 54, 2.2, 2.0))
    fig.add('slipper.r', 'slipper', ellipse(48.4, 53.4, 2.2, 3.4))
    fig.add('leg.l', 'skin', capsule(37, 54, 43.5, 57, 2.4, 2.1))
    fig.add('slipper.l', 'slipper', ellipse(45.6, 56.4, 2.4, 3.6))
    # 睡裙：上身和站着一样，到屁股这里折向右下盖住大腿，裙摆搭在膝盖上
    dress = [(21, 32), (33, 32), (36.5, 36), (37.5, 44), (44, 48.5), (45.5, 52), (42, 56.5),
             (30, 56), (hx - 9, hy + 4), (15.5, 44), (16.5, 36)]
    fig.add('dress', 'towel', poly(dress, round_=3), _cloth(tex))
    if action == 'read':
        # 远侧的手扶着书的右边，书立在胸前，近侧的胳膊从下面托着
        fig.add('farsleeve', 'sleeve', chain([(34, 35), (38.5, 40), (39.5, 43)], [2.9, 2.6, 2.3]), sleeve)
        # 书：看到的是封底，上沿露出一排书页
        fig.add('cover', 'cover', poly([(28.5, 37), (40.5, 39.2), (41, 49.5), (29, 47.5)], round_=1.5))
        if k:   # 翻页：一页从书脊翻起来，立在书上面
            fig.add('page', 'pages', poly([(29.5, 36), (33.5, 31.5), (35.5, 32.5), (33, 37.2)], round_=1))
        fig.add('pages', 'pages', poly([(28.5, 35.2), (40.5, 37.4), (40.5, 39.6), (28.5, 37.4)], round_=0.8))
        fig.add('farhand', 'skin', ellipse(40.2, 43.6, 2.0, 2.3))
        fig.add('sleeve', 'sleeve', chain([(18.5, 35), (19.5, 42.5), (28, 46)], [3.3, 3.0, 2.7]), sleeve)
        fig.add('hand', 'skin', ellipse(30.6, 46, 2.3, 2.2))
    else:
        # 毯子：从胸口一直盖到膝盖，近侧垂下来一点，拖鞋露在外面
        b = 0.6 * k
        blanket = [(15, 39 - b), (26, 37.2 - b), (37, 38.4 - b), (42, 44), (47, 49.5), (46.5, 54), (41, 58.6),
                   (28, 58.4), (17.5, 56), (13.6, 48)]

        def plaid(i, j, v, n, s):
            u, w = (i + 2 * j) % 8, (i - 2 * j) % 8   # 格子线顺着等距方向斜着走
            if u < 1.2 and w < 1.2:
                v += 1.6
            elif u < 1.2 or w < 1.2:
                v += 0.8
            if j >= 57 and i % 2:
                v -= 0.8  # 流苏
            return v
        fig.add('blanket', 'blanket', poly(blanket, round_=3), plaid)
    head.front(fig)

    img = fig.render()
    if action == 'read':
        _pattern(img, fig, None, [(19, 41), (31, 49)], ((36, 38), (54, 56)))
    head.features(img, fig, eyes or ('down' if action == 'read' else 'shut'),
                  'sleep' if action == 'sleep' else 'smile')
    return img


def _chair():
    from sprites import armchair
    return armchair.scene(False)


def _in_chair(img, zeds=()):
    """把坐着的画面放进带 Zzz 余量的大画布，再挖掉被靠近观众的扶手挡住的像素。返回 (图, anchor)。"""
    out = Image(SEAT_W, SEAT_H)
    out.blit(img, 0, SEAT_TOP)
    hu, hv = iso.to_screen(*HIP_WORLD)
    anchor = (round(HIP[0] - hu), round(HIP[1] + SEAT_TOP - hv))
    res = _chair()
    for j in range(SEAT_H):
        for i in range(SEAT_W):
            if out.px[j][i] is None:
                continue
            u, v = i - anchor[0] - res.umin, j - anchor[1] - res.vmin
            if 0 <= v < len(res.names) and 0 <= u < len(res.names[0]) and res.names[v][u] in NEAR_ARM:
                out.px[j][i] = None
    for (gx, gy), glyph in zeds:
        # 浅色的 Z 外面描一圈深色，墙再亮也看得清
        ring = ['o' * (len(glyph[0]) + 2)] * (len(glyph) + 2)
        for j, row in enumerate(ring):
            for i in range(len(row)):
                if any(0 <= j - 1 + dj < len(glyph) and 0 <= i - 1 + di < len(glyph[0]) and glyph[j - 1 + dj][i - 1 + di] == 'z'
                       for dj in (-1, 0, 1) for di in (-1, 0, 1)):
                    stamp(out, ['o'], gx - 1 + i, gy - 1 + j, COLORS)
        stamp(out, glyph, gx, gy, COLORS)
    return out, anchor


def frames(action):
    """一个动作的全部帧（Image 列表）和 anchor。"""
    n = ACTIONS[action]['frames']
    if action == 'stand':
        a, b = _standing(), _standing(eyes='shut')
        out = [a] * n
        out[-2] = b
        return out, ANCHOR
    if action == 'warm':
        a, b, c = _standing('warm0'), _standing('warm1'), _standing('warm1', 'shut')
        out = [a if (f // 4) % 2 == 0 else b for f in range(n)]
        out[-2] = c
        return out, ANCHOR
    if action == 'read':
        a, b, c = _seated('read'), _seated('read', eyes='shut'), _seated('read', 1)
        imgs = [a] * n
        imgs[10] = b
        imgs[19] = imgs[20] = c
        out = [_in_chair(i) for i in imgs]
        return [o[0] for o in out], out[0][1]
    # sleep：两个 Z 从头的右上方一格一格往上飘，吸气时毯子鼓起一点
    small, big = ZED
    rise = [((45, 13), (51, 6)), ((45, 12), (51, 5)), ((46, 11), (52, 3)), ((46, 10), None)]
    out = []
    for f in range(n):
        s, bg = rise[f % 4]
        zeds = [(s, small)] + ([(bg, big)] if bg else [])
        out.append(_in_chair(_seated('sleep', 1 if f >= 4 else 0), zeds))
    return [o[0] for o in out], out[0][1]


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
    out = []
    sh, sh_anchor = _shadow()
    for action, a in ACTIONS.items():
        imgs, anchor = frames(action)
        # 坐进沙发的动作排在沙发和扶手上的毛毯之间
        bias = 1 if a['pos'] == (32, 90) else 0
        out.append(Sprite(f'faye_{action}', sheet(imgs), anchor, frames=a['frames'], frame_ms=a['ms'],
                          z_bias=bias, pos=a['pos'], meta={'faye': action}))
        if not bias:
            out.append(Sprite(f'faye_{action}_shadow', sh, sh_anchor, layer='shadow', pos=a['pos'],
                              meta={'faye': action}))
    return out
