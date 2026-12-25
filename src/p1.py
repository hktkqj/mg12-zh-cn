"""Shared record validation, Japanese references and glyph allocation."""
import re
import os
from pathlib import Path
from mgraw import Archive, BE16, GAMES, TOKEN, DATA, as_json, load_json, require, sha
from fonts import double_map, single, glyph, BASE
from glyphs import Renderer, pixels, png, pack

EXTRA={0x8140, 0x8177, 0x8178, 0x8187, 0x8145}

def archives():
    originals=load_json(DATA/"originals.json")
    root=Path(os.environ["MG12_GAME"])
    backup=Path(os.environ.get("MG12_ORIGINALS",root/"_mg12zh"/"20367927"))
    result={}
    for game,layout in GAMES.items():
        en=root/f"fr/stage/{game}/cache/ovr_stm/ovr_eu/english.raw"
        jp=root/f"jp/stage/{game}/cache/ovr_stm/japanese.raw"
        if not en.is_file() or sha(en.read_bytes())!=originals[game]['en']:
            en=backup/game/"english.raw"
        pair=[]
        for name,path in [('en',en),('jp',jp)]:
            blob=path.read_bytes()
            require(sha(blob)==originals[game][name], f"Wrong Steam build: {game} {name}")
            pair.append(Archive(layout,blob))
        result[game]=tuple(pair)
    return result

def reference(r, jp):
    """Use explicit ranges only for known menu offsets. Other rows are suggestions."""
    key, g, i = r.id.split(".")
    group, idx = int(g), int(i)
    j = idx
    method = "same_position"
    if r.raw in (b"-", b"n") or not r.raw.strip():
        return [], "placeholder"
    if (key, group) == ("mg1", 15):
        if 141 <= idx <= 145:
            return [], "unpaired"
        if idx >= 146:
            j, method = idx - 5, "menu_offset"
    elif (key, group) == ("mg2", 22):
        if 37 <= idx <= 49:
            j, method = idx - 1, "menu_offset"
        elif idx in (51, 52):
            return [jp[group, pos] for pos in (49, 50, 51)], "shared_note"
        elif idx >= 54:
            j, method = idx - 2, "menu_offset"
    ref = jp.get((group, j))
    if ref is None:
        return [], "unpaired"
    if ref.raw == r.raw:
        method = "identical"
    return [ref], method


def make_project(en, ja):
    jp = {(r.group, r.index): r for r in ja.records}
    rows, used = [], set()
    for rec in en.records:
        refs, method = reference(rec, jp)
        used.update(ref.id for ref in refs)
        text = rec.raw.decode("cp932")
        rows.append(dict(id=rec.id, en=text, jp_ids=[ref.id for ref in refs],
                         jp="\n".join(ref.raw.decode("cp932") for ref in refs) or None,
                         reference=method, controls=TOKEN.findall(text), zh=None))
    left = {r.id:r.raw.decode("cp932") for r in ja.records if r.id not in used}
    return dict(game=en.layout.game, build=20367927, en_sha256=en.sha256, jp_sha256=ja.sha256,
                records=rows, jp_unpaired=left)


def edits(doc, expected):
    require(isinstance(doc, dict) and isinstance(doc.get("records"), list) and
            dict(doc, records=[]) == dict(expected, records=[]), "工程标头或日文附录已改变")
    require(len(doc["records"]) == len(expected["records"]), "记录数不符")
    changes = {}
    for row, orig in zip(doc["records"], expected["records"]):
        rid = orig["id"]
        require(isinstance(row, dict) and "zh" in row and dict(row, zh=None) == orig,
                f"{rid} 仅可编辑 zh 字段")
        text = row["zh"]
        if text is None or text == row["en"]:
            continue
        require(isinstance(text, str) and text.strip() and
                all(c == "\n" or c.isprintable() for c in text), f"{rid} 空白或非法字符")
        require(orig["reference"] != "placeholder", f"{rid} 为占位符")
        require(TOKEN.findall(text) == orig["controls"], f"{rid} 控制码或图标改变")
        require(orig["en"].count("\n\n") == text.count("\n\n"), f"{rid} 分段数改变")
        changes[rid] = text
    return changes


def available(arcs):
    reserved = EXTRA.copy()
    for pair in arcs.values():
        for arc in pair:
            reserved.update(double_map(arc.fonts[4].body)[1])
            for rec in arc.records:
                for c in rec.raw.decode("cp932"):
                    raw = c.encode("cp932")
                    if len(raw) == 2:
                        reserved.add(int.from_bytes(raw, "big"))
    # Stay in the common lead-byte range, away from punctuation, controls and icons.
    for hi in (*range(0x88, 0xa0), *range(0xe0, 0xeb)):
        for lo in range(0x40, 0xfd):
            code = hi*256 + lo
            if lo in (0x5c, 0x7c, 0x7f) or code in reserved:
                continue
            try:
                ch = BE16.pack(code).decode("cp932")
            except UnicodeDecodeError:
                continue
            yield code


def allocate(arcs, chars, previous):
    pool = list(available(arcs))
    valid = set(pool)
    codes = {}
    for c, hx in previous.items():
        require(len(c) == 1 and ord(c) > 127 and re.fullmatch("[0-9A-F]{4}", hx)
                and int(hx,16) in valid, f"非法或占用的码位 {c} {hx}")
        codes[c] = int(hx,16)
    used = set(codes.values())
    require(len(used) == len(codes), "码位重复")
    free = iter(code for code in pool if code not in used)
    require(len(set(chars) | set(codes)) <= len(pool), "两作共用码位不足")
    for ch in sorted(set(chars) - set(codes)):
        codes[ch] = next(free)
    return codes, len(pool)


def extend(font, chars, codes, render):
    count, old = double_map(font)
    new = bytearray(font)
    indices = {}
    for ch in sorted(chars, key=codes.get):
        code = codes[ch]
        idx = count + len(indices)
        require(code not in old and code not in EXTRA and idx <= 65535, "索引冲突或溢出")
        BE16.pack_into(new, 4 + 2*(code - 0x8000), idx)
        new.extend(render.render(ch))
        indices[ch] = idx
    return bytes(new), indices
