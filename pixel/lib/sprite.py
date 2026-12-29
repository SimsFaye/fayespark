"""sprite 脚本的输出单位，以及直接在屏幕上逐像素画的工具（火焰、窗外这类不需要光照的东西）。"""

from .png import Image

# 图层：数字越大越靠上。object 层内部再按落地点深度排序。
# emissive 是自发光的东西（灯笼），放在前端的明暗叠加层（z 5000 起）上面，夜里不会被压暗。
LAYERS = {'floor': 0, 'wall': 10, 'rug': 20, 'shadow': 30, 'object': 100, 'emissive': 5010}


class Sprite:
    """
    img:      图像；动画是横向排开的 sprite sheet，每帧宽 img.w // frames
    anchor:   所属物件的世界原点在（单帧）图里的像素坐标
    layer:    见 LAYERS
    z_bias:   同一物件的几层之间的先后（比如火焰压在壁炉上面）
    variants: {名字: Image}，几张同尺寸的图里同一时间只显示一张（比如不同天气的窗外）
    meta:     额外信息，其中 points 里的屏幕坐标（相对世界原点）会被换算成画布坐标
    pos:      落地点（世界坐标）；不填就用 build.py 里 LAYOUT 给这个脚本的位置。小人每个动作在不同的地方
    """

    def __init__(self, name, img=None, anchor=(0, 0), layer='object', frames=1, frame_ms=0,
                 z_bias=0, variants=None, meta=None, pos=None):
        self.name, self.img, self.anchor, self.layer, self.pos = name, img, anchor, layer, pos
        self.frames, self.frame_ms, self.z_bias = frames, frame_ms, z_bias
        self.variants = variants
        self.meta = meta or {}

    @property
    def size(self):
        img = self.img or next(iter(self.variants.values()))
        return img.w // self.frames, img.h


def from_result(name, res, layer='object', z_bias=0, **kw):
    """render() 的结果拆成物件本身和地面投影两层。"""
    out = [Sprite(name, res.img, res.anchor, layer=layer, z_bias=z_bias, **kw)]
    if res.shadow is not None:
        # 季节性的物件，投影跟着一起出现或藏起来
        meta = {k: v for k, v in (kw.get('meta') or {}).items() if k in ('season', 'seasonOff')}
        out.append(Sprite(f'{name}_shadow', res.shadow, res.anchor, layer='shadow', meta=meta))
    return out


def paint(umin, vmin, w, h, fn):
    """逐像素画一张图。fn(u, v, i, j) 返回 RGBA 或 None；(u, v) 是像素中心相对世界原点的屏幕坐标。"""
    img = Image(w, h)
    for j in range(h):
        v = vmin + j + 0.5
        for i in range(w):
            img.px[j][i] = fn(umin + i + 0.5, v, i, j)
    return img


def sheet(frames):
    """几帧同尺寸的图横向拼成一张 sprite sheet。"""
    w, h = frames[0].w, frames[0].h
    out = Image(w * len(frames), h)
    for k, f in enumerate(frames):
        for j in range(h):
            out.px[j][k * w:(k + 1) * w] = f.px[j]
    return out


def on_left_wall(tex, x=0.0):
    """把左墙面上的平面贴图变形成屏幕上的图（贴墙变形）。

    tex: {(列, 行): RGBA}，列是 y 的整数格（[y, y+1)），行是 z 的整数格。
    返回 (img, anchor)，anchor 是世界原点在图里的像素坐标。
    每个屏幕像素中心反算回墙面坐标再取最近的格子，所以墙上的水平线变成干净的 2:1 线。
    """
    import math
    cols = [c for c, _ in tex]
    rows = [r for _, r in tex]
    c0, c1, r0, r1 = min(cols), max(cols) + 1, min(rows), max(rows) + 1
    umin, umax = math.floor(x - c1), math.ceil(x - c0)
    vmin = math.floor((x + c0) / 2 - r1)
    vmax = math.ceil((x + c1) / 2 - r0)

    def px(u, v, i, j):
        y = x - u
        z = (x + y) / 2 - v
        return tex.get((math.floor(y), math.floor(z)))

    return paint(umin, vmin, umax - umin, vmax - vmin, px), (-umin, -vmin)


def cutout(results, keep, extra=()):
    """几次 render() 的结果里只留零件名以 keep 开头的像素，裁到共同的最小范围。

    其余零件只用来挡住视线和投下阴影（比如杯子后面的咖啡机、杯子底下的桌面）。
    extra 是另外要包进图里的屏幕点（相对世界原点），给事后画上去的热气留位置。
    返回 (帧列表, anchor)。
    """
    import math
    pts = list(extra)
    for res in results:
        for j, row in enumerate(res.names):
            for i, n in enumerate(row):
                if n and n.startswith(keep):
                    pts.append((res.umin + i, res.vmin + j))
    umin = math.floor(min(p[0] for p in pts))
    vmin = math.floor(min(p[1] for p in pts))
    w = math.floor(max(p[0] for p in pts)) - umin + 1
    h = math.floor(max(p[1] for p in pts)) - vmin + 1
    frames = []
    for res in results:
        img = Image(w, h)
        for j, row in enumerate(res.names):
            for i, n in enumerate(row):
                if n and n.startswith(keep):
                    img.px[res.vmin + j - vmin][res.umin + i - umin] = res.img.px[j][i]
        frames.append(img)
    return frames, (-umin, -vmin)
