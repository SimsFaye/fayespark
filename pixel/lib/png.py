"""只用标准库的 RGBA 图像和 PNG 输出。"""

import struct
import zlib


def load(path):
    """读 8 位、不隔行的 RGB / RGBA PNG（photos.py 写出来的就是这种）。"""
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'{path}: not a PNG')
    pos, idat = 8, b''
    while pos < len(data):
        n, t = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if t == b'IHDR':
            w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', body)
            if depth != 8 or ctype not in (2, 6) or interlace:
                raise ValueError(f'{path}: only 8-bit RGB/RGBA, non-interlaced PNGs are supported')
        elif t == b'IDAT':
            idat += body
        pos += 12 + n
    bpp = 4 if ctype == 6 else 3
    raw = zlib.decompress(idat)
    stride = w * bpp
    img = Image(w, h)
    prev = bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        for x in range(w):
            px = line[x * bpp:(x + 1) * bpp]
            img.px[y][x] = (px[0], px[1], px[2], px[3] if bpp == 4 else 255)
    return img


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
