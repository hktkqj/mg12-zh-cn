"""Local RAW reader, writer and byte-preserving round trip."""
import hashlib
import json
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
BUILD = 20367927
MASK = 0x3FFFFFFF
HEIGHTS = (24, 12, 18, 24)
TOKEN = re.compile(r"\\(?:[BS]-?\d+|[^\n])?|\|[^\n]?")
BE32 = struct.Struct(">I")
BE16 = struct.Struct(">H")


@dataclass(frozen=True)
class Layout:
    game: str
    blocks: int
    text: int
    font: int
    group_count: int
    text_groups: tuple
    max_bytes: int


GAMES = {
    "mg1": Layout("mg1", 77, 72, 75, 17, (3, 4, 5, 6, 7, 8, 9, 13, 14, 15), 2047),
    "mg2": Layout("mg2", 49, 2, 48, 24, tuple(range(24)), 32767),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            require(key not in obj, f"重复 JSON 键 {key}")
            obj[key] = value
        return obj

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def as_json(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


@dataclass(frozen=True)
class Chunk:
    offset: int
    flags: int
    body: bytes

    def wrap(self, body):
        require(len(body) <= MASK, "块长度超过 30 位")
        return BE32.pack(self.flags | len(body)) + body


def chunks(data, base=0):
    result = []
    pos = 0
    while pos < len(data):
        require(pos + 4 <= len(data), f"块头截断 @ {base + pos:#x}")
        word = BE32.unpack_from(data, pos)[0]
        end = pos + 4 + (word & MASK)
        require(end <= len(data), f"块越界 @ {base + pos:#x}")
        result.append(Chunk(base + pos, word & ~MASK, data[pos + 4:end]))
        pos = end
    return result


def children(chunk, count):
    parts = chunks(chunk.body, chunk.offset + 4)
    require(len(parts) == count, f"{chunk.offset:#x} 预期 {count} 个子块，实际 {len(parts)}")
    return parts


@dataclass(frozen=True)
class Record:
    id: str
    group: int
    index: int
    offset: int
    flag: bytes
    raw: bytes

    def export(self):
        text = self.raw.decode("cp932")
        require(text.encode("cp932") == self.raw, f"{self.id} 编码不能无损往返")
        return dict(id=self.id, group=self.group, index=self.index,
                    offset=hex(self.offset), bytes=len(self.raw), flag=self.flag.hex() or None,
                    sha256=sha(self.raw), controls=TOKEN.findall(text), source=text,
                    translation=None)


class Archive:
    def __init__(self, layout, data):
        self.layout = layout
        self.sha256 = sha(data)
        top = chunks(data)
        require(len(top) == 1, "文件必须仅有一个外层块")
        self.root = top[0]
        self.blocks = children(self.root, layout.blocks)
        self.groups = children(self.blocks[layout.text], layout.group_count)
        self.fonts = children(self.blocks[layout.font], 5)
        self.records = []
        for group in layout.text_groups:
            self.records.extend(self._records(group))

    def _records(self, group):
        part = self.groups[group]
        data = part.body
        pos = index = 0
        has_flag = int(self.layout.game == "mg1")
        while pos < len(data):
            key = f"{self.layout.game}.{group:02}.{index:03}"
            require(pos + has_flag + 2 <= len(data), f"{key} 记录头截断")
            flag = data[pos:pos + has_flag]
            size = BE16.unpack_from(data, pos + has_flag)[0]
            pos += has_flag + 2
            require(size <= self.layout.max_bytes and pos + size <= len(data),
                    f"{key} 长度超限或正文截断")
            yield Record(key, group, index, part.offset + 4 + pos, flag, data[pos:pos + size])
            pos += size
            index += 1

    def project(self):
        return dict(format=1, build=BUILD, game=self.layout.game, locale="en-EU",
                    source_sha256=self.sha256, records=[r.export() for r in self.records])

    def _encode(self, row, rec):
        key = rec.id
        original = rec.export()
        require(isinstance(row, dict) and "translation" in row and
                dict(row, translation=None) == original, f"{key} 记录错位或源字段被修改")
        text = row["translation"]
        if text is None:
            text = original["source"]
        require(isinstance(text, str) and len(text) > 0, f"{key} 译文须为非空字符串或 null")
        require(TOKEN.findall(text) == original["controls"], f"{key} 控制序列或图标顺序改变")
        require(all(c == "\n" or c.isprintable() or c == "\u3000" for c in text),
                f"{key} 存在不可打印字符，请用 LF 换行")
        try:
            raw = text.encode("cp932")
        except UnicodeEncodeError as exc:
            raise ValueError(f"{key} CP932 不能表示 {text[exc.start:exc.end]!r}") from exc
        require(raw.decode("cp932") == text, f"{key} CP932 往返发生变化")
        require(len(raw) <= self.layout.max_bytes, f"{key} 正文长度超过上限")
        return raw

    def rebuild(self, project):
        expected = self.project()
        require(isinstance(project, dict) and "records" in project and
                dict(project, records=[]) == dict(expected, records=[]),
                "工程版本、作品或源文件校验值不匹配")
        rows = project["records"]
        require(isinstance(rows, list) and len(rows) == len(self.records), "记录总数不匹配")
        streams = {g: bytearray() for g in self.layout.text_groups}
        allowed = {c for item in expected["records"] for c in item["source"]}
        bodies = []
        for rec, row in zip(self.records, rows):
            raw = self._encode(row, rec)
            if raw != rec.raw:
                # The English font has very few double-byte glyphs. Do not silently
                # turn new characters into slot zero, or assume all slots support them.
                extra = set(row["translation"]) - allowed
                extra = {c for c in extra if not 32 <= ord(c) <= 126}
                require(not extra, f"{rec.id} 英文字库尚未验证这些字符 {sorted(extra)!r}")
                if self.layout.game == "mg2":
                    words = TOKEN.sub(" ", row["translation"]).split()
                    require(all(len(w.encode("cp932")) <= 47 for w in words),
                            f"{rec.id} MG2 无断点文字超过 47 字节，请检查换行")
            streams[rec.group].extend(rec.flag + BE16.pack(len(raw)) + raw)
            bodies.append(raw)
        text = b"".join(part.wrap(streams.get(i, part.body)) for i, part in enumerate(self.groups))
        payload = b"".join(part.wrap(text if i == self.layout.text else part.body)
                           for i, part in enumerate(self.blocks))
        output = self.root.wrap(payload)
        other = Archive(self.layout, output)
        require([(r.id, r.flag, r.raw) for r in other.records] ==
                [(r.id, r.flag, b) for r, b in zip(self.records, bodies)], "写回后记录复核失败")
        for i, part in enumerate(self.blocks):
            if i != self.layout.text:
                require(part.body == other.blocks[i].body, f"非文本块 {i} 改变")
        for i, part in enumerate(self.groups):
            if i not in streams:
                require(part.body == other.groups[i].body, f"非文本组 {i} 改变")
        return output
