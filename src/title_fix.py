"""8x8 menu atlas paths."""
from PIL import Image, ImageDraw
from glyphs import face
from mgraw import chunks,require

TITLE = {
    "mg1": (62, 0, 15, (8,9,11,12,13,14,15,142)),
    "mg2": (24, 55, 22, tuple(range(22,31))),
}
def cell(game, code):
    require(0xb0 <= code <= 0xdf, "标题字节越界")
    n = code - (176 if game=="mg1" else 80)
    return n % 16 * 8, n // 16 * 8


def read_cell(body, game, code):
    x,y = cell(game,code)
    return b"".join(body[8+(y+j)*128+x:8+(y+j)*128+x+8] for j in range(8))


def small_font(chars):
    font,charset,_=face(8)
    require(all(ord(c) in charset for c in chars),"8px 字体缺字")
    tiles = {}
    for c in sorted(chars):
        tile = Image.new("1",(8,8))
        ImageDraw.Draw(tile).text((0,0),c,font=font,fill=1)
        require(tile.getbbox() is not None, f"{c} 小字空白")
        tiles[c] = tile.convert("L")
    require(len({t.tobytes() for t in tiles.values()})==len(tiles), "小字重形")
    return tiles
