"""Compile the revised scripts without changing the EN record layout or page signals."""
import re
import p1
import terminology as t
from mgraw import DATA
from pages import pages, SPLIT, radio
from menus import menu
from functools import lru_cache

terms=t.load_terms()
match=t.matcher(terms)
SEED=p1.load_json(DATA/"seed.json")
ITEMS=t.translation_map(terms)
words=t.source_words(terms)
ARCS=p1.archives()
FONT=ARCS["mg2"][0].fonts[0].body
CZ={chr(b+0xff61-0xa1):b for b in range(0xa1,0xe0)}
TOKEN=re.compile(p1.TOKEN.pattern+r"|(?:Machinegun Kid|Night Fright|Jungle Evil|Red Blaster|Four Horsemen|Fire Trooper|Black Ninja|Running Man|Bloody Brad|Dirty Duck|Master Miller|Metal Gear(?: D)?|Big Boss|Hind D|WIS[,.] OhIO|KIO MARV|Kio Marv|Snatcher|R-R-L-R-L-L-R-L-L-R-R-L-R-L-R)|[a-zA-Z0-9.ｦ-ﾟ]+|……|.")
NO_START="。，、；？！：”）》』」】·…"
NO_END="“（《『「【·"
CZ_IDS={"mg2.08.000","mg2.08.001"}
units={v['zh'] for v in terms.values() if re.fullmatch("[一-龥·]{2,12}",v["zh"])}
units.update("正式开始 二楼 三楼 四楼 五楼 一楼 地下一层 地下二层 东边 西边 身上 指挥官 解决 立刻 目标 行动 发现 装备 武器 全部 主意 军事顾问 地点 通话结束 组织 没有 自己 里面 敌人 这里 离开 当心 不要 我们 你们 他们 知道 哪里 把握 听见 这个 那个 瞄准 一样 时候 一个 记得 小心 计划 信息 替代能源 潜入行动 凯尔 弗兰克 古斯塔娃 博士 司令官".split())
units.update("彼得罗维奇 马德纳博士 德拉戈 绑架 任务 你的 再确认一遍 启动 新型 新型人员探测器 一颗 臼齿 双腿 装甲 知道 先生 联系 联系上 过去 我们的 主人 一直 已经 一个 不能 就是 什么 这么 那么 你们 还有 没有 这里 那里 他们 我们 实在 准备 很快 不会 不是 现在 这次 想到 重要 秘密 开始 联络 按钮 确认 不是 突然 不过 真的 以前 潜入 看到 可以 终于 请问 喜欢 希望 任务 指挥部 身份 机会 不错 仔细 等等 发现 正在 想要 只有 之前 信号 调查 许多 怎么 为什么 说不定 一定 还是 所有 但是 问题 到底 人质 找到 地方 再见 需要 只要 如果 时候 尸体 时间 只剩 朋友 直接 告诉 当时 遇到 帮忙 帮助 消息 敌军 记者 一切 这个 这样 那样 有人 一种 只好 就算 世界 一起 一点 也许 看来 核武器 没错 因为 所以 东西 士兵 通信 无线电 生存 明白 干扰 使用 相信 感觉 上次 能够 这次 名字 最后 觉得 刚才 意思 感谢 什么人 被绑架的 看见 生命 你自己 老师 技术 关系 绝对 可能 完全 也好 解救 地下室 前面 里面 背后 记住 仍然 那些 事情 唯一 这些 生物学家 肯定 上校 那个 当年 称号 知道了 迟到 赶快 难道 居然 虽然 感情 早就 原来 另外 好像 当然 受伤 赶紧 相当 打开 根本 结束 只有 这么多 出现 真正 活下去 武装 打败 终于".split())
units.update("部队 应该 这栋楼 首领 那名 队员 位置 打听 其他 说明书 游戏说明书 新频率 游击队 练习 眼睛 用来 东侧 西侧 南侧 北侧 东西方 看守 改成 冒出来 地外环境 时速 钛装甲 退役队员 获得 逃脱 大名 布拉格 威力 拥有 保护 没收 精神 分钟 相差 多久 次数 明说 奶酪 这儿 东南角 西南角 不入流 暗杀小队 女人 生物学家 科学家 最后关头 懂得 解脱 发动 世界各地 速度 公司 机密 科研机密 政治 说好 颠倒 爆炸 绝对 突击队 救出 等待 碰到 说得 看来 过来 突破 男子 操作 受伤 一盘 强烈 东欧阵营 瞄准 当然 不知道 哪儿 关键 指挥 局势 电波 还没 学术会议 这种 那种 正在 根本 姑娘 莫桑比克 追不上".split())
TOKEN=re.compile(r"(?:[0-9]+ 号[门楼]卡?|[0-9]+ (?:楼|公里|层|分钟)|"+"|".join(sorted(units,key=lambda x:(-len(x),x)))+r")|"+TOKEN.pattern)

def table(name):
    rows={}
    for line in (DATA/name).read_text(encoding="utf8").splitlines():
        if not line.strip():continue
        rid,s=line.split(" ",1)
        p1.require(rid not in rows and s.strip(),line)
        rows[rid]=s
    return rows


@lru_cache(maxsize=8192)
def width(token):
    if token.startswith("\\"):return 0
    if token.startswith("|"):return 24
    return sum(24 if ord(c)>127 and c not in CZ else
               p1.single(FONT,0,CZ.get(c,ord(c)))[1].width for c in token)


def size(s):
    return sum(1 if ord(c)<128 or c in CZ else 2 for c in s)


def wrap(s,bound=384,tail=0):
    """Word-aware line breaking, with a shorter final line if shared with the next label."""
    if not s:return ""
    tokens=TOKEN.findall(s)
    assert "".join(tokens)==s,s
    @lru_cache(None)
    def best(i):
        if i==len(tokens):return (0,[])
        if tokens[i]==" ":return best(i+1)
        result=None
        w=0
        for j in range(i,len(tokens)):
            w+=width(tokens[j])
            if w>bound:break
            last=j==len(tokens)-1
            if not last and (tokens[j] in NO_END or tokens[j]==" " or tokens[j+1][0] in NO_START):continue
            line="".join(tokens[i:j+1])
            if size(line)+(tail if last else 0)>47 or w==0:continue
            nextpart=best(j+1)
            if nextpart is None:continue
            score=nextpart[0]+100+12*((bound-w)/bound)**2
            if not last and tokens[j][-1] not in "。！？，：；、…":score+=9
            if not last and tokens[j][-1] in "把和在的向与有将给被要也让一":score+=7
            if not last and tokens[j+1][0] in "的了着吗呢吧啊过":score+=8
            if w<75 and i:score+=8
            if result is None or result[0]>score:
                result=score,[line]+nextpart[1]
        return result
    result=best(0)
    p1.require(result is not None,"cannot wrap "+s)
    return "\n".join(result[1])


def mg1(rid,s):
    group=int(rid[4:6])
    if group in (5,6,7,9):
        s={5:"这里是 Big Boss……/",6:"这里是 Big Boss……/",7:"我是抵抗组织首领施耐德……/",
           9:"我是珍妮弗……/"}[group]+s
        if rid not in {"mg1.07.017","mg1.09.005","mg1.09.008"}:
            s+=("" if s.endswith("//") else "/")+"完毕。"
    return "\n".join(wrap(line,400 if line.startswith("R-R-L-") else 384) for line in s.split("/"))


def radio_text(row,s,stats):
    rid=row["id"]
    parts=SPLIT.split(row["en"])
    logical=list(pages(row))
    bodies=s.split("/")
    p1.require(len(logical)==len(bodies),f"{rid} {len(logical)} != {len(bodies)}")
    for (n,m,source),body in reversed(list(zip(logical,bodies))):
        assert body and body.strip()==body,(rid,body)
        idx=n*2
        prefix=m[0] if m else ""
        if m and m[1]:
            speaker=m[1]
            prefix=terms[words[speaker]]["zh"]+prefix[len(speaker):]
        if body=="@":
            assert rid in CZ_IDS
            body=source
        assert p1.TOKEN.findall(body)==p1.TOKEN.findall(source),(rid,n,source,body)
        if rid=='mg2.14.006' and n==1:
            assert "HELP! WIS. OhIO KIO MARV" in body
            body=body.replace("OhIO KIO","OhIO\nKIO")
        end=parts[idx][len(parts[idx].rstrip()):]
        suffix=(end+"".join(parts[idx+1:])).split("\n")[0]
        lines=body.split("\n")
        message="\n".join(wrap(line,384,size(suffix) if i==len(lines)-1 else 0)
                          for i,line in enumerate(lines))
        parts[idx]=prefix+message+end
        stats.append((message.count("\n")+1,rid,n,message))
    return "".join(parts)


def compose():
    stats=[]
    one=table("mg1.txt")
    equipment=table("equipment.txt")
    messages={}
    for path in sorted(DATA.glob("radio*.txt")):
        part=table(path)
        assert not set(part)&messages.keys()
        messages.update(part)
    docs={}
    paths={}
    for game in ("mg1","mg2"):
        doc=p1.make_project(*ARCS[game])
        docs[game]=doc
        for r in doc["records"]:
            rid=r["id"]
            kind="wide"
            out=SEED.get(rid) or t.pickup(r,ITEMS)
            r["zh"]=out
            if r["reference"]=="placeholder" or rid in t.CREDITS or rid in ("mg2.09.022","mg2.09.023"):
                kind="original"
            elif rid[2:] in equipment:
                out=equipment.pop(rid[2:]).replace("/","\n")
            elif rid.startswith(("mg1.15.","mg2.21.","mg2.22.","mg2.23.")):
                out,kind=menu(r,terms,match)
            elif game=="mg1" and rid[4:] in one:
                out=mg1(rid,one.pop(rid[4:]))
            elif radio(r):
                out=radio_text(r,messages.pop(rid[4:]),stats)
            elif out is None:
                raise ValueError(f"missing {rid}")
            if out==r["en"] or out is None:kind="original"
            if kind=="original":
                assert not out or out==r["en"]
                r["zh"]=None
            else:
                assert out,rid
                r["zh"]=out
            paths[rid]=kind
        p1.edits(doc,p1.make_project(*ARCS[game]))
    assert not one and not equipment and not messages,(one.keys(),equipment.keys(),messages.keys())
    return docs,paths,stats
