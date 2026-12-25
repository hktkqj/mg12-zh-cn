"""Render unmodified OFL WOFF inputs in memory. No system font installation."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import hashlib
from fontTools.ttLib import TTFont
from PIL import Image, ImageFont, ImageDraw

BASE=Path(__file__).resolve().parents[1]/"fonts"

def face(size):
    data=(BASE/f"{size}.woff").read_bytes()
    stream=BytesIO()
    with TTFont(BytesIO(data),recalcTimestamp=False) as tt:
        chars=set(tt.getBestCmap())
        tt.flavor=None
        tt.save(stream)
    return ImageFont.truetype(BytesIO(stream.getvalue()),size),chars,hashlib.sha256(data).hexdigest()

def png(image):
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def pixels(data):
    if len(data) != 144:
        raise ValueError("单个字形必须为 144 字节")
    return Image.frombytes("L", (24, 24),
        bytes(85 * ((value >> shift) & 3) for value in data for shift in (6, 4, 2, 0)))


def pack(image):
    if image.size != (24, 24) or image.mode != "L":
        raise ValueError("必须为 24×24 灰阶图")
    values = [(v + 42) // 85 for v in image.tobytes()]
    return bytes((a << 6) | (b << 4) | (c << 2) | d
                 for a,b,c,d in zip(*[iter(values)] * 4))


class Renderer:
    def __init__(self,style):
        if style!="fusion":raise ValueError(style)
        self.font,self.charset,digest=face(12)
        self.meta=dict(style=style,size=12,woff_sha256=digest)

    @lru_cache(maxsize=8192)
    def render(self, char):
        if len(char) != 1 or ord(char) not in self.charset:
            raise ValueError(f"字体缺少 {char!r}")
        tile = Image.new("1", (12, 12))
        ImageDraw.Draw(tile).text((0,10), char, fill=1, font=self.font, anchor="ls")
        if not tile.getbbox():
            raise ValueError(f"空白字形 {char!r}")
        return pack(tile.convert("L").resize((24,24), Image.Resampling.NEAREST))
