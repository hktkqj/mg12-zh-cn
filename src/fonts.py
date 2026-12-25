"""Read 2bpp font data directly from a local archive."""
import struct
from PIL import Image
from mgraw import HEIGHTS, require

BASE = 0x10004



def bitmap(raw, width, height):
    # Show coverage in four grey levels, not the game palette's raw alpha values.
    require(len(raw) == (width * height + 3) // 4, "字形像素截断")
    pixels = bytes(((b >> shift) & 3) * 85 for b in raw for shift in (6, 4, 2, 0))
    return Image.frombytes("L", (width, height), pixels[:width * height])


def single(font, slot, code):
    word = struct.unpack_from("<I", font, 8 + 4 * (code - 32))[0]
    width = ((word >> 20) & 63) + 1
    pos = 904 + (word & 0xfffff)
    # 0xFFF is used on unassigned single-byte entries in the sampled data.
    if word >> 20 == 0xfff:
        return None
    height = HEIGHTS[slot]
    return pos, bitmap(font[pos:pos + (width * height + 3) // 4], width, height)


def double_map(font):
    require(len(font) >= BASE and font[3] == 144 and (len(font) - BASE) % 144 == 0,
            "不支持的双字节布局")
    count = (len(font) - BASE) // 144
    indices = struct.unpack_from(">32768H", font, 4)
    require(max(indices) < count, "双字节字形编号越界")
    return count, {code: i for code, i in enumerate(indices, 0x8000) if i}


def glyph(font, index):
    pos = BASE + index * font[3]
    return bitmap(font[pos:pos + 144], 24, 24)
