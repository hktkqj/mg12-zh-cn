"""Scope-sensitive terminology matching, including end-game ranks."""
import re
import csv
import p1
from mgraw import DATA

TABLE=DATA/"glossary.tsv"
ITEMS = {"武器与弹药", "装备与补给", "杂物"}
RANKS = {f"mg1.15.{n:03}" for n in [*range(79,90), *range(99,110)]}
RANKS |= {f"mg2.23.{n:03}" for n in range(11)}
TOTAL_CONTINUE = {"mg1.15.124", "mg2.23.025"}
BRIEF = {"mg1.05.000", "mg1.13.000"}
CREDITS = {"mg1.14.002", "mg2.18.000"}
PICK = re.compile(r"Picked up\n([^.]+)\.( \\w)?(But it's useless\. Just throw it away! \\w)?")
SPEAKER = re.compile(r"([A-Za-z. ]+)\\[rs](?:\\[123])?:")


def require(cond, why):
    if not cond:
        raise ValueError(why)


def load_terms():
    with TABLE.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        require(next(reader) == "分类 原文 日文参考 建议译文 状态 原文变体 用法".split(), "表头不符")
        terms = {}
        for n, fields in enumerate(reader, 2):
            require(len(fields) == 7, f"第 {n} 行列数错误")
            cat, en, jp, zh, status, aliases, note = fields
            key = cat + "/" + en
            require(cat and en and zh and key not in terms, f"重复或缺值 {key}")
            require(status in {"确认", "沿用", "语境", "拟定", "原样"}, key)
            require(status != "原样" or en == zh, key)
            terms[key] = dict(cat=cat, en=en, jp=jp, zh=zh, status=status,
                              forms=[en] + (aliases.split(";") if aliases else []), note=note)
    return terms


def source_words(terms):
    words = {}
    for key,t in terms.items():
        if t["cat"] in ("界面", "结算", "评级"):
            continue
        for word in t["forms"]:
            require(word and word not in words, f"变体重复 {word}")
            words[word] = key
    return words


def matcher(terms):
    words = source_words(terms)
    alternatives = sorted(words, key=len, reverse=True)
    # Do not match the pronoun "mine", ordinary animals, or the common noun hunter.
    sensitive = {"Snake","Fox","Hunter","Mouse","Mine"}
    def pattern(w):
        literal = re.escape(w)
        if w in sensitive or terms[words[w]]["status"] == "原样":
            return literal
        return "(?i:" + literal + ")"
    reg = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(map(pattern, alternatives))
                     + r")(?![A-Za-z0-9])")
    folded = {w.lower():k for w,k in words.items()}
    labels = {t["en"]:k for k,t in terms.items() if t["cat"] in ("界面","结算")}
    labels["CONTINUE"] = "界面/CONTINUE"

    def match(row):
        rid = row["id"]
        s = " ".join(p1.TOKEN.sub(" ", row["en"]).split())
        if rid in RANKS:
            return ["评级/" + s]
        if rid in TOTAL_CONTINUE:
            return ["结算/CONTINUE"]
        if rid in CREDITS:
            return []
        if rid.startswith("mg2.21."):
            # English RAW contains Japanese location names here. ビル1F is a floor,
            # not the MG1 location ビル1. Consume the longest names first.
            locations = {j:key for key,t in terms.items()
                         if (t["cat"] == "地点与设施" or t["en"] in {"Big Boss","Gray Fox"})
                         and not t["en"].startswith("Building ")
                         for j in t["jp"].split("／") if j}
            return [locations[name] for name in re.findall(
                "|".join(map(re.escape,sorted(locations,key=len,reverse=True))), s)]
        if rid.startswith(("mg1.15.", "mg2.22.", "mg2.23.")):
            if s in labels:
                return [labels[s]]
            if re.fullmatch(r"Wallpaper [1-6]", s):
                return ["界面/WALLPAPER"]
            suffix = re.fullmatch(r"(BEST RECORD|RESULT) \( *(EASY|NORMAL) *\)", s)
            if suffix:
                return [labels[v] for v in suffix.groups()]
            if '"End Game"' in s:
                return ["界面/END GAME"]
        hits = []
        for m in reg.finditer(s):
            word = m.group()
            if word.lower() == "over" and not (rid.startswith("mg1.") and s[m.end():].strip(".! ") == ""):
                continue
            key = words.get(word,folded[word.lower()])
            if key not in hits:
                hits.append(key)
        return hits
    return match


def translation_map(terms):
    return {name:t["zh"] for t in terms.values() if t["cat"] in ITEMS for name in t["forms"]}


def pickup(row, items):
    if not row["en"].startswith("Picked up"):
        return None
    m = PICK.fullmatch(row["en"])
    require(m is not None and m[1] in items, f"拾取提示待核 {row['id']}")
    result = "获得了\n" + items[m[1]] + "。" + (m[2] or "")
    if m[3]:
        result += "没什么用，扔掉吧！ " + r"\w"
    return result
