"""小人预览：睁眼、闭眼放大 8×，旁边是放在地板色上的原大（2×）。输出到 pixel/out/faye_styles.png。

    python3 pixel/faye_styles.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lib import palette  # noqa: E402
from lib.png import Image  # noqa: E402
from sprites import faye  # noqa: E402

SCALE = 8
GAP = 4


def main():
    cell = faye.W + GAP
    big = Image(cell * 2 + GAP, faye.H + GAP * 2)
    for b, closed in enumerate((False, True)):
        big.blit(faye.draw(closed), GAP + b * cell, GAP)
    out = ROOT / 'out'
    out.mkdir(exist_ok=True)
    big.save(out / 'faye_styles.png', scale=SCALE, bg=palette.BG)
    small = Image(cell + GAP, faye.H + GAP * 2, fill=palette.pick('OAK', 4) + (255,))
    small.blit(faye.draw(), GAP, GAP)
    small.save(out / 'faye_styles_1x.png', scale=2)
    print(out / 'faye_styles.png')


if __name__ == '__main__':
    main()
