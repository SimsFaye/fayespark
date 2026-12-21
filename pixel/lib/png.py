"""只用标准库的 RGBA 图像和 PNG 输出。"""

import struct
import zlib


class Image:
    def __init__(self, w, h, fill=None):
        self.w, self.h = w, h
        self.px = [[fill] * w for _ in range(h)]  # 每个像素是 (r, g, b, a) 或 None

    def blit(self, src, x0, y0):
        """把 src 按 alpha 叠到 (x0, y0)。"""
        for y in range(src.h):
            ty = y + y0
            if not 0 <= ty < self.h:
                continue
            row, dst = src.px[y], self.px[ty]
            for x in range(src.w):
                c = row[x]
                tx = x + x0
                if c is None or not 0 <= tx < self.w:
                    continue
                if c[3] == 255 or dst[tx] is None:
                    dst[tx] = c
                else:
                    a = c[3] / 255
                    b = dst[tx]
                    dst[tx] = tuple(int(round(c[i] * a + b[i] * (1 - a))) for i in range(3)) + (255,)

    def save(self, path, scale=1, bg=None):
        rows = bytearray()
        for y in range(self.h * scale):
            rows.append(0)
            src = self.px[y // scale]
            line = bytearray()
            for x in range(self.w):
                c = src[x]
                if c is None:
                    c = bg + (255,) if bg else (0, 0, 0, 0)
                elif bg and c[3] < 255:
                    a = c[3] / 255
                    c = tuple(int(round(c[i] * a + bg[i] * (1 - a))) for i in range(3)) + (255,)
                line += bytes(c) * scale
            rows += line

        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

        ihdr = struct.pack('>IIBBBBB', self.w * scale, self.h * scale, 8, 6, 0, 0, 0)
        with open(path, 'wb') as f:
            f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
                    + chunk(b'IDAT', zlib.compress(bytes(rows), 9)) + chunk(b'IEND', b''))
