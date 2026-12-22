"""全局色板。所有 sprite 脚本只能从这里取色。

每个色阶（ramp）从暗到亮 7 级，下标 0..6。
FLUFF / LINEN / WOOD 来自沙发试验 draw_sofa.py，其余为第 0 阶段新增。
"""


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def _ramp(*colors):
    return [hx(c) for c in colors]


RAMPS = {
    # 羊羔绒
    'FLUFF': _ramp('#5f4a3a', '#a08a72', '#bfac92', '#d5c5aa', '#e6d9c2', '#f2e9d8', '#fdf8ee'),
    # 亚麻
    'LINEN': _ramp('#5a4838', '#a8967f', '#c2b29a', '#d6c8b0', '#e4d9c5', '#efe7d7', '#f7f2e6'),
    # 深色木头（家具腿、墙顶封边）
    'WOOD': _ramp('#2e1a10', '#4a2b1a', '#6b3f25', '#8c5633', '#ad7047', '#c98d60', '#ddb084'),
    # 地板：蜂蜜色橡木
    'OAK': _ramp('#3a2216', '#5c3823', '#7c5032', '#9c6a42', '#b98552', '#d2a066', '#e7bd82'),
    # 墙面：偏暖的奶油色，比沙发的白更深更黄，让沙发能从墙上跳出来
    'CREAM': _ramp('#5e4636', '#8a6c55', '#b39274', '#cfae8a', '#e2c6a0', '#efd9b6', '#f8ead0'),
    # 壁炉砖
    'BRICK': _ramp('#3a1e18', '#5e2f24', '#7e4030', '#9a543c', '#b46a4c', '#c98763', '#dcaa86'),
    # 炉膛内部的烟灰
    'SOOT': _ramp('#120c0a', '#1d1410', '#2a1d17', '#3a2820', '#4d362a', '#634636', '#7a5844'),
    # 火焰（自发光，不受光照）
    'FIRE': _ramp('#5a1a0e', '#9a2e12', '#d14f1a', '#f07f24', '#f9ae3e', '#fdd77a', '#fff3c4'),
    # 灰石（炉前石板）和阴天
    'GRAY': _ramp('#1c1f26', '#2c313b', '#40464f', '#585e66', '#737a80', '#90979b', '#b3b9ba'),
    # 鼠尾草绿（毛毯）
    'SAGE': _ramp('#2c3a30', '#3f5244', '#566b59', '#6f846f', '#8a9d86', '#a8b8a0', '#c8d4bd'),
    # 墨绿（植物）
    'LEAF': _ramp('#13241a', '#1d3524', '#284a2f', '#356139', '#457a45', '#5f9653', '#86b56e'),
    # 陶土（花盆）
    'CLAY': _ramp('#3d1f15', '#5e2f1f', '#80412a', '#9e5535', '#b96c45', '#cf8a5f', '#e2ad85'),
    # 旧玫瑰色（地毯、笔记本）
    'ROSE': _ramp('#3e2228', '#5e3338', '#7f4848', '#9c5e58', '#b8796c', '#cf9a87', '#e4bfa8'),
    # 窗外：白天、黄昏、夜晚的天空，远山
    'SKY_DAY': _ramp('#5f87a8', '#7299b8', '#86abc6', '#9bbdd3', '#b2cfdf', '#cbe0ea', '#e6f1f4'),
    'SKY_DUSK': _ramp('#3b3156', '#5a3f66', '#83506e', '#b06470', '#d77f6f', '#eda574', '#f7cd8e'),
    'SKY_NIGHT': _ramp('#0b1020', '#111a30', '#18243f', '#223150', '#2e4062', '#3e5276', '#56698c'),
    'HILL': _ramp('#141e1c', '#1e2b27', '#2a3a33', '#384b40', '#4a5f50', '#5f7663', '#7a9179'),
    # 串灯的纸灯笼（自发光，不受光照）
    'LANTERN': _ramp('#7a3e1a', '#b4602a', '#e08c42', '#f4b260', '#fbd08a', '#fde6b4', '#fff8e6'),
    # 第 2 阶段：小人的皮肤（偏白的暖调亚裔肤色）和头发（近黑，带一点冷紫的光泽）
    'SKIN': _ramp('#6a4034', '#a8705e', '#cf9a84', '#e6b8a0', '#f2cdb6', '#f9dfcc', '#fff0e4'),
    'HAIR': _ramp('#120c10', '#1e161c', '#2b2129', '#3a2e38', '#4d404c', '#665a66', '#857a86'),
    # 卧室门的粉色门套、围巾的蓝绿条纹
    # 卧室门套：接近白的淡粉，亮面是 #f5d6db
    'BLUSH': _ramp('#6e4c52', '#9c787e', '#bf9ca2', '#d8b8bd', '#e8c8cd', '#f5d6db', '#fbe9eb'),
    'PINK': _ramp('#5c2a33', '#8a3f4a', '#b45a63', '#d6767c', '#e9989a', '#f4b8b6', '#fcd9d4'),
    'TEAL': _ramp('#132c2e', '#1d4042', '#2a5a5a', '#3a7572', '#52908a', '#73aba2', '#9cc8bd'),
}

# 单色
SHADOW = hx('#3a2a20')   # 投影，配合 alpha 使用
BG = hx('#2b211c')       # 画布背景（放不下的部分也用它补边）
GLASS = hx('#f4f7f2')    # 玻璃反光，配合 alpha 使用
RAIN = hx('#9fb6c8')     # 雨丝（前端粒子用）
SNOW = hx('#f3f1ea')     # 雪花（前端粒子用）


SINGLES = {'GLASS': GLASS, 'SHADOW': SHADOW}


def pick(ramp, level):
    if ramp in SINGLES:
        return SINGLES[ramp]
    r = RAMPS[ramp]
    return r[max(0, min(len(r) - 1, int(level)))]


def css(color):
    return '#%02x%02x%02x' % color


# 照片映射到色板时用的颜色：自发光的火焰和灯笼不算，免得照片里冒出发光的橙色；
# 小人用的皮肤和头发、门和围巾的粉色蓝绿是后加的，也不算，免得已经生成的照片换色
PHOTO_RAMPS = [k for k in RAMPS if k not in ('FIRE', 'LANTERN', 'SKIN', 'HAIR', 'PINK', 'TEAL', 'BLUSH')]
_PHOTO_COLORS = sorted({c for k in PHOTO_RAMPS for c in RAMPS[k]})
_nearest_cache = {}


def nearest(rgb):
    """色板里离 rgb 最近的颜色（按人眼对绿色更敏感加权）。"""
    key = tuple(int(c) for c in rgb[:3])
    hit = _nearest_cache.get(key)
    if hit is None:
        r, g, b = key
        hit = min(_PHOTO_COLORS, key=lambda c: 2 * (c[0] - r) ** 2 + 4 * (c[1] - g) ** 2 + 3 * (c[2] - b) ** 2)
        _nearest_cache[key] = hit
    return hit
