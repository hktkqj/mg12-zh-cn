"""MGZH-v1: concatenate source slices and new bytes. No standalone game assets."""
import struct
import difflib
from mgraw import Archive, require

MAGIC = b"MGZH01\r\n"
OP = struct.Struct("<II")
INSERT = 0xffffffff


def make_delta(layout, source, result):
    src, dst = Archive(layout, source), Archive(layout, result)
    patch = bytearray(MAGIC)
    pending = bytearray()

    def flush():
        if pending:
            patch.extend(OP.pack(INSERT, len(pending)))
            patch.extend(pending)
            pending.clear()

    def copy(offset, size):
        if size:
            flush()
            patch.extend(OP.pack(offset, size))

    def aligned(offset, a, b):
        # Atlas and pre-existing font data have the same length on each side.
        require(len(a) == len(b), "fixed-size region changed length")
        i = 0
        while i < len(b):
            j = i
            while j < len(b) and a[j] == b[j]:
                j += 1
            if j-i >= 8:
                copy(offset+i, j-i)
            else:
                pending.extend(b[i:j])
            i = j
            while i < len(b) and a[i] != b[i]:
                pending.append(b[i])
                i += 1

    def edited_record(old, new):
        if old.raw == new.raw:
            copy(old.offset-len(old.flag)-2, len(old.flag)+2+len(old.raw))
            return
        pending.extend(new.flag + struct.pack(">H", len(new.raw)))
        start = old.offset
        # Match repeated controls and the Czech text against the player's own record.
        j = 0
        for s,d,n in difflib.SequenceMatcher(None, old.raw, new.raw, autojunk=False).get_matching_blocks():
            if n >= 6:
                pending.extend(new.raw[j:d])
                copy(start+s,n)
                j = d+n
        pending.extend(new.raw[j:])

    pending.extend(result[:4])
    atlas = {"mg1":62, "mg2":24}[layout.game]
    for idx,(x,y) in enumerate(zip(src.blocks,dst.blocks,strict=True)):
        if x.body == y.body and x.flags == y.flags:
            copy(x.offset, 4+len(x.body))
            continue
        require(idx in {layout.text,layout.font,atlas}, "unexpected edited block")
        pending.extend(result[y.offset:y.offset+4])
        if idx == atlas:
            aligned(x.offset+4,x.body,y.body)
        elif idx == layout.text:
            for group,(a,b) in enumerate(zip(src.groups,dst.groups,strict=True)):
                if a.body == b.body:
                    copy(a.offset,4+len(a.body))
                    continue
                pending.extend(result[b.offset:b.offset+4])
                for old,new in zip(src.records,dst.records,strict=True):
                    if old.group == group:
                        edited_record(old,new)
        else:
            for a,b in zip(src.fonts,dst.fonts,strict=True):
                pending.extend(result[b.offset:b.offset+4])
                aligned(a.offset+4, a.body, b.body[:len(a.body)])
                # The infinity glyph is reused from each original English archive.
                for pos in range(len(a.body),len(b.body),144):
                    glyph = b.body[pos:pos+144]
                    old = a.body.find(glyph,0x10004)
                    if old >= 0:
                        copy(a.offset+4+old,len(glyph))
                    else:
                        pending.extend(glyph)
    flush()
    return bytes(patch)


def apply(source, patch, expected_size):
    require(patch.startswith(MAGIC), "bad header")
    i, out = len(MAGIC), bytearray()
    while i < len(patch):
        require(i+OP.size <= len(patch), "incomplete op")
        off,n = OP.unpack_from(patch,i)
        i += OP.size
        require(n and len(out)+n <= expected_size, "incorrect length")
        if off == INSERT:
            require(i+n <= len(patch), "truncated data")
            out.extend(patch[i:i+n])
            i += n
        else:
            require(off+n <= len(source), "bad source slice")
            out.extend(source[off:off+n])
    require(len(out) == expected_size, "incomplete output")
    return bytes(out)
