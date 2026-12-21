"""把照片墙的原图处理成像素版。整套像素管线里只有这个脚本需要 Pillow（读 JPEG / HEIC 以外的常见格式）。

    pip install pillow
    python3 pixel/photos.py            处理 pixel/input/photos/ 里的全部照片
    python3 pixel/photos.py --clean    另外删掉 pixel/photos/ 里原图已经不在的像素版

原图放在 pixel/input/photos/（已 gitignore，不进仓库）。每张照片居中裁成正方形，缩到 96×96，
用 Bayer 抖动落到全局色板上，写成 pixel/photos/<id>.png（提交进仓库）。id 取文件名，转成小写加连字符。
之后跑 python3 pixel/build.py photowall：墙上的小图（10×10）和弹窗里的大图都从这个 96×96 版来，
pixel/photos/ 里一有照片，样例照片就不再出现。照片说明写在 src/data/room/photos.ts。

想让某张照片裁得偏一点，在文件名里加 @left / @right / @top / @bottom，比如 cat@top.jpg。
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lib import palette  # noqa: E402
from lib.shade import bayer  # noqa: E402

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit('photos.py needs Pillow: pip install pillow')

INPUT = ROOT / 'input' / 'photos'
OUTPUT = ROOT / 'photos'
SIZE = 96
DITHER = 18          # 抖动强度（RGB 单位），越大颗粒越明显
EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff', '.bmp'}
ALIGN = {'left': (0, 0.5), 'right': (1, 0.5), 'top': (0.5, 0), 'bottom': (0.5, 1)}


def photo_id(path):
    stem = path.stem.split('@')[0]
    pid = re.sub(r'[^a-z0-9]+', '-', stem.lower()).strip('-')
    if not pid:
        raise ValueError(f'{path.name}: cannot make an id from this file name')
    return pid


def pixelate(path):
    img = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    align = ALIGN.get(path.stem.split('@')[1], (0.5, 0.5)) if '@' in path.stem else (0.5, 0.5)
    img = ImageOps.fit(img, (SIZE, SIZE), Image.Resampling.LANCZOS, centering=align)
    out = Image.new('RGB', (SIZE, SIZE))
    src, dst = img.load(), out.load()
    for y in range(SIZE):
        for x in range(SIZE):
            t = bayer(x, y) * DITHER
            dst[x, y] = palette.nearest([c + t for c in src[x, y]])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clean', action='store_true', help='remove pixel versions whose original is gone')
    args = ap.parse_args()

    if not INPUT.exists():
        sys.exit(f'put photos in {INPUT} first')
    OUTPUT.mkdir(exist_ok=True)
    seen = {}
    for path in sorted(INPUT.iterdir()):
        if path.suffix.lower() not in EXTS:
            continue
        pid = photo_id(path)
        if pid in seen:
            sys.exit(f'{path.name} and {seen[pid]} both become "{pid}", rename one of them')
        seen[pid] = path.name
        pixelate(path).save(OUTPUT / f'{pid}.png')
        print(f'{path.name} -> pixel/photos/{pid}.png')
    if args.clean:
        for png in OUTPUT.glob('*.png'):
            if png.stem not in seen:
                png.unlink()
                print(f'removed pixel/photos/{png.name}')
    print('next: python3 pixel/build.py photowall, then add captions in src/data/room/photos.ts')


if __name__ == '__main__':
    main()
