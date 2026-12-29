"""生成客厅的全部像素素材和 manifest.json。

    python3 pixel/build.py                     生成全部，并拼一张样板图到 pixel/out/
    python3 pixel/build.py armchair --preview  只生成沙发，额外输出 6× 预览图到 pixel/out/

素材写到 public/room/sprites/，提交进仓库；pixel/out/ 只用来本地看图，已 gitignore。
"""

import argparse
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lib import iso, palette  # noqa: E402
from lib.png import Image  # noqa: E402
from lib.sprite import LAYERS  # noqa: E402

PUBLIC = ROOT.parent / 'public' / 'room'
OUT = ROOT / 'out'

CANVAS = (640, 360)
# 房间世界原点（里侧墙角地面）在画布上的像素位置
ORIGIN = (320, 180)

# 每个 sprite 脚本在房间里的落地点（世界坐标）。一个脚本可以输出好几层（比如壁炉 + 火焰）。
LAYOUT = {
    'room': (0, 0),
    'window': (0, 48),
    'rug': (88, 86),
    'plant': (13, 15),
    'armchair': (32, 90),
    'table': (82, 100),
    'kotatsu': (82, 100),   # 冬季替换茶几，同一个落地点
    'fireplace': (80, 0),
    'season_winter': (80, 0),
    'photowall': (0, 0),
    'bookshelf': (8, 144),
    'cart': (152, 92),
    'cups': (82, 100),   # 和茶几同一个落地点
    'faye': (76, 44),
    'door': (138, 0),
    'coatrack': (162, 10),
}

# 样板图里用哪个变体，小人做哪个动作
SAMPLE_VARIANT = 'day-clear'
SAMPLE_FAYE = 'read'
PREVIEW_SCALE = 6
SAMPLE_SCALES = (1, 2, 3)


def place(module, sprite):
    wx, wy = sprite.pos or LAYOUT[module]
    iso.check_floor_pos(wx, wy)
    du, dv = (int(c) for c in iso.to_screen(wx, wy))
    ox, oy = ORIGIN[0] + du, ORIGIN[1] + dv
    w, h = sprite.size
    x, y = ox - sprite.anchor[0], oy - sprite.anchor[1]
    if x < 0 or y < 0 or x + w > CANVAS[0] or y + h > CANVAS[1]:
        print(f'  warning: {sprite.name} sticks out of the {CANVAS[0]}x{CANVAS[1]} canvas', file=sys.stderr)
    depth = wx + wy
    z = LAYERS[sprite.layer] + (depth * 2 if sprite.layer == 'object' else 0) + sprite.z_bias
    entry = {
        'module': module,
        'width': w,
        'height': h,
        'x': x,
        'y': y,
        'z': z,
        'pos': [wx, wy],
        'layer': sprite.layer,
        'frames': sprite.frames,
        'frameMs': sprite.frame_ms,
    }
    if sprite.variants:
        entry['files'] = {k: f'sprites/{sprite.name}_{k}.png' for k in sprite.variants}
    else:
        entry['file'] = f'sprites/{sprite.name}.png'
    for key, value in sprite.meta.items():
        if key == 'points':
            entry['points'] = {k: [[ox + u, oy + v] for u, v in pts] for k, pts in value.items()}
        else:
            entry[key] = value
    return entry


def save(sprite):
    d = PUBLIC / 'sprites'
    if sprite.variants:
        for k, img in sprite.variants.items():
            img.save(d / f'{sprite.name}_{k}.png')
    else:
        sprite.img.save(d / f'{sprite.name}.png')


def first_frame(sprite):
    img = sprite.img or sprite.variants.get(SAMPLE_VARIANT) or next(iter(sprite.variants.values()))
    w, h = sprite.size
    out = Image(w, h)
    for j in range(h):
        out.px[j] = img.px[j][:w]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*', help='only build these sprite scripts')
    ap.add_argument('--faye', default=SAMPLE_FAYE, help='which of her actions goes in the sample (or "away")')
    ap.add_argument('--season', default='', help='comma-separated seasonal layers to include in sample (e.g. "winter")')
    ap.add_argument('--preview', action='store_true', help=f'also write {PREVIEW_SCALE}x previews to pixel/out/')
    args = ap.parse_args()

    names = args.names or list(LAYOUT)
    unknown = [n for n in names if n not in LAYOUT]
    if unknown:
        ap.error(f'unknown sprite(s): {", ".join(unknown)}; known: {", ".join(LAYOUT)}')

    (PUBLIC / 'sprites').mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)

    path = PUBLIC / 'manifest.json'
    old = json.loads(path.read_text()) if path.exists() else {}
    sprites = {k: v for k, v in old.get('sprites', {}).items()
               if v.get('module') in LAYOUT and v['module'] not in names}
    built = {}
    for module in names:
        t = time.time()
        for sprite in importlib.import_module(f'sprites.{module}').build():
            save(sprite)
            sprites[sprite.name] = place(module, sprite)
            built[sprite.name] = sprite
            if args.preview:
                first_frame(sprite).save(OUT / f'{sprite.name}_{PREVIEW_SCALE}x.png', scale=PREVIEW_SCALE, bg=palette.BG)
        print(f'{module}: {time.time() - t:.1f}s')

    order = list(LAYOUT)
    sprites = dict(sorted(sprites.items(), key=lambda kv: (order.index(kv[1]['module']), kv[1]['z'], kv[0])))
    manifest = {
        'canvas': {'width': CANVAS[0], 'height': CANVAS[1]},
        'origin': list(ORIGIN),
        'colors': {
            'background': palette.css(palette.BG),
            'rain': palette.css(palette.RAIN),
            'snow': palette.css(palette.SNOW),
            'highlight': palette.css(palette.pick('FIRE', 3)),
            'steam': palette.css(palette.pick('LINEN', 6)),     # 茶几上那杯的热气
            'fizz': palette.css(palette.pick('LANTERN', 6)),    # 柠檬水的气泡  # 悬停描边：要在白相纸和奶油墙上也看得见
        },
        'sprites': sprites,
    }
    path.write_text(json.dumps(manifest, indent=2) + '\n')

    # 删掉不再用到的旧图（比如从 souvenirs.json 里去掉的明信片）
    used = {f for s in sprites.values() for f in ([s['file']] if 'file' in s else s['files'].values())}
    for png in (PUBLIC / 'sprites').glob('*.png'):
        if f'sprites/{png.name}' not in used:
            png.unlink()

    if len(names) == len(LAYOUT):
        active_seasons = {s.strip() for s in args.season.split(',') if s.strip()}
        sample = Image(*CANVAS)
        for name in sorted(built, key=lambda k: sprites[k]['z']):
            entry = sprites[name]
            if 'brew' in entry or 'cup' in entry:
                continue  # 平时隐藏，泡了饮料才出现
            if 'season' in entry and entry['season'] not in active_seasons:
                continue
            if entry.get('seasonOff') in active_seasons:
                continue  # 冬天茶几换成被炉  # 季节装饰默认不放进常规样板，可用 --season winter 预览
            if 'faye' in entry and entry['faye'] != args.faye:
                continue  # 同一时间只做一个动作（不在家时只有便签）
            if entry.get('hideWhen') == args.faye:
                continue  # 睡觉时毯子盖在她身上；出门时外套穿走了
            sample.blit(first_frame(built[name]), sprites[name]['x'], sprites[name]['y'])
        for s in SAMPLE_SCALES:
            sample.save(OUT / f'sample_{s}x.png', scale=s, bg=palette.BG)
        print(f'sample: {OUT}/sample_{{{",".join(map(str, SAMPLE_SCALES))}}}x.png')


if __name__ == '__main__':
    main()
