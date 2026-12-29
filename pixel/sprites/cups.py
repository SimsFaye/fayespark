"""茶几上泡好的那杯：每种饮料一层，平时隐藏，前端按 sessionStorage 里记的那杯显示一层。

杯子放在桌面靠里、笔记本旁边的空地上。坐标和茶几（table.py）一样，所以 LAYOUT 里的落地点也和茶几一样。
热气和气泡由前端按 points 画在粒子层上：top 是液面中心，bottom 是液体底部中心（柠檬水的气泡从这里往上冒）。
"""

from lib import iso
from lib.render import Part, render
from lib.sprite import Sprite, cutout
from sprites import table
from sprites.cart import DRINKS, cup_parts

# ---- 可调参数 ----
SPOT = (-4.0, -7.0)   # 杯子在桌面上的位置（茶几本地坐标）
SEED = 91


def _table_top():
    """只用来挡住视线和接住杯子的阴影，不画出来。"""
    return [
        Part('top', table.wood, sdf=table.sdf_top,
             aabb=((-table.TOP_R, -table.TOP_R, table.TOP_Z), (table.TOP_R, table.TOP_R, table.top_z1))),
        table.notebook_part(table.top_z1),
        table.pen_part(table.top_z1),
    ]


def cups(occluders, z0, prefix='cup_', meta=None):
    """每种饮料一层放在桌上的杯子。occluders 是桌面和桌上的东西，z0 是桌面高度。被炉（kotatsu.py）也用。"""
    out = []
    for drink, d in DRINKS.items():
        parts, surface, bottom = cup_parts(drink, *SPOT, z0, 1.0, 'cup_', done=True)
        frames, anchor = cutout([render(occluders + parts, margin=1, seed=SEED)], 'cup_')
        out.append(Sprite(f'{prefix}{drink}', frames[0], anchor, z_bias=2, meta={
            'cup': drink,
            'hot': d['hot'],
            'points': {'top': [iso.to_screen(*surface)], 'bottom': [iso.to_screen(*bottom)]},
            **(meta or {}),
        }))
    return out


def build():
    return cups(_table_top(), table.top_z1, meta={'seasonOff': 'winter'})
