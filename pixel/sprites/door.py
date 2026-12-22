"""右墙靠前的卧室门：奶白色门板（上面一大格、下面一小格凸起的门芯），粗粗的亚麻白门套（比门板略灰一点，靠光影分开），顶上一道更宽的门楣，金色圆把手。
参考 Faye 给的像素卧室门截图（2026-12-22）。大门在看不见的那两面墙上，不画。

本地坐标：原点在右墙面（y=0）上、门中线的地面处，x 沿墙，y 朝房间里，z 向上。
"""

from lib.render import Part, render
from lib.shade import intensity
from lib.shape import box
from lib.sprite import Sprite

# ---- 可调参数 ----
HALF_W = 15        # 门板半宽（沿 x），约 0.5 米
HEIGHT = 108       # 门板高，约 1.85 米
SLAB_T = 0.6       # 门板比墙面凸出多少
TRIM = 5           # 门套宽
TRIM_T = 2.4       # 门套凸出墙面
HEAD = 6           # 门楣高
HEAD_OVER = 1.5    # 门楣比门套两边多出来的宽度
INSET = 3.5        # 门芯离门板边
UPPER = (40, HEIGHT - 6)    # 上面那格高门芯的上下沿
LOWER = (10, 32)            # 下面那格矮门芯
KNOB = (-11.5, 50)  # 门把手的 x, z（在左边，免得被衣帽架挡住）
SEED = 41


def _slab(h):
    return 'FLUFF', 2.6 + intensity(h) * 3.0, 0.3


def _panel(h):
    lv = 3.4 + intensity(h) * 3.0
    if h.n[2] > 0.5:
        lv += 0.6
    return 'FLUFF', lv, 0.2


def _trim(h):
    lv = 3.2 + intensity(h) * 3.2  # 和门板的奶白接近，亚麻色阶略灰，能分出边
    if h.n[2] > 0.5:
        lv += 0.6
    return 'LINEN', lv, 0.3


def _knob(h):
    return 'LANTERN', 2.4 + intensity(h) * 3.6, 0


def sdf_knob(p):
    kx, kz = KNOB
    return box(p, (kx, SLAB_T + 1.3, kz), (0.9, 1.3, 0.9)) - 0.6


def _parts():
    hw, t, tt, st = HALF_W, TRIM, TRIM_T, SLAB_T
    head_lo, head_hi = HEIGHT + 1, HEIGHT + 1 + HEAD
    parts = [
        Part('slab', _slab, box=((-hw, -0.5, 0), (hw, st, HEIGHT)), outline=(1, 3), shadow=False),
        Part('trim_l', _trim, box=((-hw - t, 0, 0), (-hw, tt, head_lo)), outline=(1, 3), shadow=False),
        Part('trim_r', _trim, box=((hw, 0, 0), (hw + t, tt, head_lo)), outline=(1, 3), shadow=False),
        Part('trim_t', _trim, box=((-hw, 0, HEIGHT), (hw, tt, head_lo)), outline=(1, 3), shadow=False),
        Part('head', _trim, box=((-hw - t - HEAD_OVER, 0, head_lo), (hw + t + HEAD_OVER, tt + 1.2, head_hi)),
             outline=(1, 3), shadow=False),
        Part('knob', _knob, sdf=sdf_knob, aabb=((KNOB[0] - 2, st, KNOB[1] - 2), (KNOB[0] + 2, st + 3.5, KNOB[1] + 2)),
             outline=(1, 3), shadow=False),
    ]
    for name, (z0, z1) in (('upper', UPPER), ('lower', LOWER)):
        parts.append(Part(f'panel_{name}', _panel, box=((-hw + INSET, st, z0), (hw - INSET, st + 1.0, z1)),
                          outline=(1, 1), shadow=False))
    return parts


def build():
    res = render(_parts(), margin=1, seed=SEED)
    return [Sprite('door', res.img, res.anchor, layer='wall', z_bias=1)]
