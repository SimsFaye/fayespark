"""等距像素渲染器。

对每个逻辑像素的中心发一条正交视线：
- 盒子零件（墙、地板）用解析求交，快且边缘是精确的 2:1 台阶；
- 距离场零件（沙发等软体）用球面步进求交，梯度求法线。
求到交点后交给零件自己的 material 决定色阶和明暗，再做 Bayer 抖动、选择性描边和地面投影。
每个像素只采样一次中心点，不做抗锯齿。
"""

import math

from . import iso, palette
from .png import Image
from .shade import LIGHT, bayer, boucle, dither, lambert
from .shape import box as sd_box

EPS_HIT = 0.01
MAX_STEPS = 128
STEP = 0.8  # 带噪声的距离场不严格，步子缩一点防止穿透


class Part:
    """一个零件。

    box:      (lo, hi) 轴对齐盒子，解析求交
    sdf:      p -> 距离；必须同时给 aabb=(lo, hi)
    smooth:   可选，不带毛边噪声的距离场，用来算法线、遮蔽和投影，避免表面发脏
    material: hit -> (ramp, level, dither_amp)
    outline:  (dark, lit) 轮廓色阶：背光侧（左、下）用 dark，迎光侧（上、右）最多到 lit；None 表示不描边
    crease:   被更靠前的边挡住时压暗几级（零件之间的分界线）
    tex:      羊羔绒纹理强度
    shadow:   是否计算接收投影
    """

    def __init__(self, name, material, sdf=None, box=None, aabb=None, outline=None,
                 crease=1, tex=0.0, shadow=True, smooth=None):
        if sdf is not None and aabb is None:
            raise ValueError(f'{name}: sdf part needs aabb')
        self.name, self.material, self.sdf, self.box = name, material, sdf, box
        self.smooth = smooth or sdf
        self.aabb = box if box is not None else aabb
        self.outline, self.crease, self.tex, self.shadow = outline, crease, tex, shadow


class Hit:
    __slots__ = ('p', 'n', 'diffuse', 'shadow', 'ao', 'i', 'j', 'part')


def _aabb_center_half(lo, hi):
    return (tuple((a + b) / 2 for a, b in zip(lo, hi)),
            tuple((b - a) / 2 for a, b in zip(lo, hi)))


class Scene:
    def __init__(self, parts):
        self.parts = parts
        self.sdf_parts = [(k, p, *_aabb_center_half(*p.aabb)) for k, p in enumerate(parts) if p.sdf]
        self.box_parts = [(k, p) for k, p in enumerate(parts) if p.box]
        if self.sdf_parts:
            los = [p.aabb[0] for _, p, _, _ in self.sdf_parts]
            his = [p.aabb[1] for _, p, _, _ in self.sdf_parts]
            self.sdf_lo = tuple(min(c) for c in zip(*los))
            self.sdf_hi = tuple(max(c) for c in zip(*his))

    def dist(self, p, smooth=False):
        best, who = 1e9, -1
        for k, part, c, h in self.sdf_parts:
            if sd_box(p, c, h) > best:
                continue
            d = part.smooth(p) if smooth else part.sdf(p)
            if d < best:
                best, who = d, k
        return best, who

    def normal(self, part, p, e=0.3):
        f = part.smooth
        x, y, z = p
        nx = f((x + e, y, z)) - f((x - e, y, z))
        ny = f((x, y + e, z)) - f((x, y - e, z))
        nz = f((x, y, z + e)) - f((x, y, z - e))
        n = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        return nx / n, ny / n, nz / n

    def soft_shadow(self, p, light=LIGHT, k=6.0):
        if not self.sdf_parts:
            return 1.0
        lo, hi = self.sdf_lo, self.sdf_hi
        res, t = 1.0, 0.8
        for _ in range(48):
            q = (p[0] + light[0] * t, p[1] + light[1] * t, p[2] + light[2] * t)
            if any(q[a] < lo[a] - 1 or q[a] > hi[a] + 1 for a in range(3)):
                break
            d, _ = self.dist(q, smooth=True)
            res = min(res, k * d / t)
            if res < 0.02:
                return 0.0
            t += max(d, 0.4)
        return max(0.0, min(1.0, res))

    def ao(self, p, n):
        """环境光遮蔽：沿法线采几个点，离别的表面越近越暗。零件交界处的折痕靠它出来。"""
        occ = 0.0
        for t, wt in ((1.5, 0.45), (3.0, 0.35), (5.5, 0.2)):
            d, _ = self.dist((p[0] + n[0] * t, p[1] + n[1] * t, p[2] + n[2] * t), smooth=True)
            occ += wt * max(0.0, t - d) / t
        return max(0.0, 1 - occ * 1.8)

    def march(self, x0, y0, s_hi, s_lo):
        s = s_hi
        for _ in range(MAX_STEPS):
            d, k = self.dist((x0 + s, y0 + s, s))
            if d < EPS_HIT:
                return s, k
            s -= max(d, EPS_HIT) * iso.INV_SQRT3 * STEP
            if s < s_lo:
                return None
        return None


def render(parts, margin=1, floor_shadow=None, seed=0):
    """渲染一个 sprite，返回 (Image, anchor)。anchor 是世界原点在图里的像素坐标。

    floor_shadow: dict(alpha, ao, ao_strength, cast, pad)，在 z=0 地面上画半透明投影。
    """
    scene = Scene(parts)

    # ---- 包围盒投影到屏幕，确定图像范围 ----
    corners = []
    boxes = [p.aabb for p in parts]
    if floor_shadow:
        lo = scene.sdf_lo
        hi = scene.sdf_hi
        pad = floor_shadow.get('pad', 6)
        boxes.append(((lo[0] - pad, lo[1] - pad, 0), (hi[0] + pad, hi[1] + pad, 0)))
    for lo, hi in boxes:
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    corners.append(iso.to_screen(x, y, z))
    umin = math.floor(min(c[0] for c in corners)) - margin
    umax = math.ceil(max(c[0] for c in corners)) + margin
    vmin = math.floor(min(c[1] for c in corners)) - margin
    vmax = math.ceil(max(c[1] for c in corners)) + margin
    w, h = umax - umin, vmax - vmin

    part_buf = [[-1] * w for _ in range(h)]
    depth_buf = [[0.0] * w for _ in range(h)]
    level_buf = [[0] * w for _ in range(h)]
    ramp_buf = [[None] * w for _ in range(h)]
    shadow_buf = [[0] * w for _ in range(h)]  # 地面投影 alpha
    glass_buf = [[None] * w for _ in range(h)]  # 半透明像素

    tex_parts = any(p.tex for p in parts)
    tex = boucle(w, h, seed) if tex_parts else {}

    for j in range(h):
        v = vmin + j + 0.5
        for i in range(w):
            u = umin + i + 0.5
            x0, y0 = iso.ray_base(u, v)

            best_s, best_k, best_n = -1e9, -1, None
            for k, part in scene.box_parts:
                lo, hi = part.box
                ex, ey, ez = hi[0] - x0, hi[1] - y0, hi[2]
                s_enter = min(ex, ey, ez)
                s_exit = max(lo[0] - x0, lo[1] - y0, lo[2])
                if s_enter >= s_exit and s_enter > best_s:
                    best_s, best_k = s_enter, k
                    best_n = (1, 0, 0) if s_enter == ex else (0, 1, 0) if s_enter == ey else (0, 0, 1)

            if scene.sdf_parts:
                lo, hi = scene.sdf_lo, scene.sdf_hi
                s_hi = min(hi[0] - x0, hi[1] - y0, hi[2])
                s_lo = max(lo[0] - x0, lo[1] - y0, lo[2], best_s)
                if s_hi > s_lo:
                    r = scene.march(x0, y0, s_hi, s_lo)
                    if r:
                        best_s, best_k = r
                        best_n = None

            if best_k < 0:
                if floor_shadow:
                    shadow_buf[j][i] = _floor_shadow(scene, x0, y0, i, j, floor_shadow)
                continue

            part = parts[best_k]
            hit = Hit()
            hit.p = (x0 + best_s, y0 + best_s, best_s)
            hit.n = best_n or scene.normal(part, hit.p)
            hit.diffuse = lambert(hit.n)
            hit.shadow = 1.0
            hit.ao = 1.0
            if part.shadow:
                n = hit.n
                q = (hit.p[0] + n[0] * 0.6, hit.p[1] + n[1] * 0.6, hit.p[2] + n[2] * 0.6)
                hit.shadow = scene.soft_shadow(q)
                hit.ao = scene.ao(hit.p, n)
            hit.i, hit.j, hit.part = i, j, part.name

            res = part.material(hit)
            if res[0] is None:  # 透明（比如玻璃），挡住视线但不画
                part_buf[j][i] = -2
                continue
            ramp, level, amp = res[:3]
            if part.tex:
                level += tex.get((i, j), 0) * part.tex
            if len(res) > 3:  # 半透明（玻璃反光），不参与描边
                part_buf[j][i] = -2
                glass_buf[j][i] = (palette.pick(ramp, dither(level, i, j, amp)) + (res[3],), part.name)
                continue
            top = len(palette.RAMPS[ramp]) - 1
            part_buf[j][i] = best_k
            depth_buf[j][i] = iso.depth(*hit.p)
            level_buf[j][i] = max(0, min(top, dither(level, i, j, amp)))
            ramp_buf[j][i] = ramp

    _outline(parts, part_buf, depth_buf, level_buf, w, h)

    img = Image(w, h)
    shadow = Image(w, h) if floor_shadow else None
    names = [[None] * w for _ in range(h)]
    for j in range(h):
        for i in range(w):
            k = part_buf[j][i]
            if k >= 0:
                img.px[j][i] = palette.pick(ramp_buf[j][i], level_buf[j][i]) + (255,)
                names[j][i] = parts[k].name
            elif glass_buf[j][i]:
                img.px[j][i], names[j][i] = glass_buf[j][i]
            elif shadow_buf[j][i]:
                shadow.px[j][i] = palette.SHADOW + (shadow_buf[j][i],)
    return Result(img, shadow, (-umin, -vmin), names, umin, vmin, ramp_buf)


class Result:
    """img：物件本身；shadow：地面投影（单独一层）；anchor：世界原点在图里的像素坐标；
    names：每个像素属于哪个零件；ramps：每个像素用的色阶；umin/vmin：图像左上角对应的屏幕坐标（相对世界原点）。"""

    def __init__(self, img, shadow, anchor, names, umin, vmin, ramps):
        self.img, self.shadow, self.anchor = img, shadow, anchor
        self.names, self.umin, self.vmin, self.ramps = names, umin, vmin, ramps

    def at(self, u, v):
        """屏幕点 (u, v) 处的 (零件名, 色阶)，图外返回 (None, None)。"""
        i, j = int(u - self.umin), int(v - self.vmin)
        if 0 <= i < self.img.w and 0 <= j < self.img.h:
            return self.names[j][i], self.ramps[j][i]
        return None, None


def _floor_shadow(scene, x0, y0, i, j, cfg):
    lo, hi = scene.sdf_lo, scene.sdf_hi
    pad = cfg.get('pad', 6)
    if not (lo[0] - pad <= x0 <= hi[0] + pad and lo[1] - pad <= y0 <= hi[1] + pad):
        return 0
    d, _ = scene.dist((x0, y0, 1.0))
    ao = max(0.0, 1 - d / cfg.get('ao', 5.0)) * cfg.get('ao_strength', 0.9)
    cast = (1 - scene.soft_shadow((x0, y0, 0.3))) * cfg.get('cast', 0.5)
    amount = max(ao, cast)
    if amount <= 0:
        return 0
    alpha = cfg.get('alpha', 110)
    if amount > 0.8:
        return alpha
    return alpha if bayer(i, j) + 0.5 < amount else 0


_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_BACKLIT = ((-1, 0), (0, 1))  # 主光从屏幕右上来，左边和下边是背光侧


def _outline(parts, part_buf, depth_buf, level_buf, w, h, jump=4.0):
    out = [row[:] for row in level_buf]
    for j in range(h):
        for i in range(w):
            k = part_buf[j][i]
            if k < 0:
                continue
            part = parts[k]
            empty, nearer = [], False
            for dx, dy in _DIRS:
                x, y = i + dx, j + dy
                if not (0 <= x < w and 0 <= y < h) or part_buf[y][x] < 0:
                    empty.append((dx, dy))
                elif depth_buf[y][x] > depth_buf[j][i] + jump:
                    nearer = True
            lv = level_buf[j][i]
            if empty and part.outline:
                dark, lit = part.outline
                lv = dark if any(e in _BACKLIT for e in empty) else min(lv, lit)
            elif nearer:
                lv -= part.crease
            out[j][i] = max(0, lv)
    for j in range(h):
        level_buf[j][:] = out[j]
