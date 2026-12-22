"""小人预览：每个动作一行，列出这个动作里不重复的帧，放大 6×。输出到 pixel/out/faye_styles.png。
坐着的动作会挖掉被扶手挡住的像素，所以预览里看到的就是房间里的样子（扶手本身不画）。

    python3 pixel/faye_styles.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lib import palette  # noqa: E402
from lib.png import Image  # noqa: E402
from sprites import faye  # noqa: E402

SCALE = 6
GAP = 4


def main():
    rows = []
    for action in faye.ACTIONS:
        imgs, _ = faye.frames(action)
        seen, uniq = set(), []
        for img in imgs:
            key = tuple(tuple(r) for r in img.px)
            if key not in seen:
                seen.add(key)
                uniq.append(img)
        rows.append(uniq)
    cw = max(img.w for r in rows for img in r) + GAP
    ch = max(img.h for r in rows for img in r) + GAP
    big = Image(cw * max(len(r) for r in rows) + GAP, ch * len(rows) + GAP)
    for y, r in enumerate(rows):
        for x, img in enumerate(r):
            big.blit(img, GAP + x * cw, GAP + y * ch + (ch - GAP - img.h))
    out = ROOT / 'out'
    out.mkdir(exist_ok=True)
    big.save(out / 'faye_styles.png', scale=SCALE, bg=palette.BG)
    print(out / 'faye_styles.png')


if __name__ == '__main__':
    main()
