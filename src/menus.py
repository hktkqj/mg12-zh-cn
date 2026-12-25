"""UI variants. Separate 8px tile vocabulary and compact single-byte stat labels."""
import re
import p1
import terminology as t
import title_fix
from mgraw import DATA
from PIL import Image
import struct

SMALL = {"mg1": (15,{0,*range(3,10),*range(11,16),55,56,57,58,141,142}),
         "mg2": (22,{*range(17,33),35})}
SHARED = {"mg1":set(),"mg2":{"mg2.22.024"}}
TILE_LABELS = {
    "mg1": {0:"无线电",3:"生命",4:"等级",5:"选择装备",6:"选择武器",7:"配件",
            55:"游戏结束",56:"继续",57:"退出",58:"时间",141:"望远镜"},
    "mg2": {17:"选择装备",18:"选择武器",19:"配件",20:"切换",21:"计时器",
            31:"继续",32:"结束",35:"时间"}
}
COMPACT_LABELS = {
    "PLAY TIME":"用时","SAVE":"存档","CONTINUE":"续关","ALERT MODE":"警报",
    "HUMANS KILLED":"击杀","RATION USED":"口粮","TOTAL TIME":"总用时","MISSION RECORD":"战绩",
    "BEST RECORD":"最佳纪录","USED":"已用","NOT USED":"未用",
    "GRAY FOX":"灰狐","Tank":"坦克","BIG BOSS":"Big Boss","METAL GEAR D":"Metal Gear D"
}
LOCATION = {
    "潜入ポイント":"潜入点","ザンジバービル":"桑给巴尔大楼","タワービル":"塔楼",
    "通風孔":"通风口","正面入口":"正门入口","正面扉":"正门","ゴミ処理場":"垃圾处理场",
    "迷いの森":"迷失森林","倉庫":"仓库","砂地":"沙地","南口":"南门","螺旋階段":"螺旋楼梯",
    "屋上":"屋顶","クレバス":"裂谷","バイオ研究所":"生物实验室","収容所":"收容所",
    "グレイ・フォックス戦":"灰狐之战","ビッグボス戦":"Big Boss 之战","脱出ポイントへ":"前往撤离点"
}


def location(s):
    for src,dst in LOCATION.items():
        s=s.replace(src,dst)
    assert not re.search("[ァ-ヿぁ-ゟ]",s), s
    return s


def menu(row,terms,match):
    rid=row["id"]
    game,grp,pos=rid.split(".")
    group,i=int(grp),int(pos)
    raw=row["en"]
    s=raw.strip()
    if row["reference"]=="placeholder" or rid in t.RANKS or s in {"???","？？？",":","__ : __"} or s.isnumeric():
        return None,"original"
    if rid.startswith("mg2.21."):
        return location(s),"wide"
    prefix=" "*(len(raw)-len(raw.lstrip(" ")))
    if group==SMALL[game][0] and i in SMALL[game][1]:
        value=TILE_LABELS[game].get(i)
        return (prefix+value if value else row["zh"]),"tile"
    if rid=="mg1.15.159":
        return ' '+chr(10)+'选择“结束游戏”时，\n将保存当前画面设置。',"wide"
    if rid=="mg2.22.051":
        return "选择“结束游戏”时，","wide"
    if rid=="mg2.22.052":
        return "将保存当前画面设置。","wide"
    if rid in {"mg1.15.001","mg1.15.002"}:
        return ("发送" if i==1 else "接收"),"compact"
    if row["zh"]:
        return row["zh"],"wide"
    if s.startswith("Wallpaper "):
        return prefix+"壁纸 "+s[-1],"wide"
    if rid=="mg2.22.008":
        return "头号粉丝","wide"
    if s in {"YES","NO","MENU"}:
        return {"YES":"是","NO":"否","MENU":"菜单"}[s],"compact"
    if group==23 or (game=="mg1" and (64<=i<=94 or 99<=i<=140 or i in (143,144))) or rid in {"mg2.22.033","mg2.22.034"}:
        suffix=re.fullmatch(r"(BEST RECORD|RESULT) \( *(EASY|NORMAL) *\)",s)
        if suffix:
            return ("最佳纪录" if s.startswith("BEST") else "成绩")+(" (简单)" if "EASY" in s else " (普通)"),"compact"
        if s in COMPACT_LABELS:
            return COMPACT_LABELS[s],"compact"
        if s.isupper() and (group==23 and i<19):
            return None,"original"
        return terms[match(row)[0]]["zh"],"compact"
    return prefix+terms[match(row)[0]]["zh"],"wide"


def palette(arc,game,tiles,compact):
    # Reuse only unreferenced EU extension cells. Preserve tested title code assignments.
    baseline=p1.load_json(DATA/"encoding.json")["games"][game]["title_codes"]
    small={c:int(v,16) for c,v in baseline.items()}
    taken={ch.encode("cp932")[0] for r in arc.records for ch in r.raw.decode("cp932")
           if len(ch.encode("cp932"))==1}
    need={c for s in tiles.values() for c in s if c!=" "}
    free=[n for n in range(0xb0,0xe0) if n not in taken and n not in small.values()]
    more=sorted(need-set(small))
    p1.require(len(free)>=len(more),f"{game} tile capacity: {len(need)}")
    small.update(zip(more,free))
    p1.require(need==small.keys(),"Unexpected title changes")
    shared={c for rid in SHARED[game] for c in tiles[rid].strip()}
    medium={c:small[c] for c in sorted(shared)}
    other={c for s in compact.values() for c in s if ord(c)>127}-shared
    free=[n for n in range(0xa1,0xe0) if n not in taken and n not in medium.values()]
    p1.require(len(free)>=len(other),f"{game} compact {len(other)} > {len(free)}")
    medium.update(zip(sorted(other),free))
    return small,medium


def tile_bank(arc,game,codes):
    b,sub,*_=title_fix.TITLE[game]
    parts=title_fix.chunks(arc.blocks[b].body)
    body=bytearray(parts[sub].body)
    bg,ink=(1,109) if game=="mg1" else (0,2)
    masks=title_fix.small_font(set(codes))
    for c,code in codes.items():
        x,y=title_fix.cell(game,code)
        for r in range(8):
            for j in range(8):
                body[8+(y+r)*128+x+j]=ink if masks[c].getpixel((j,r)) else bg
        assert title_fix.read_cell(body,game,code)==bytes(ink if i else bg for i in masks[c].tobytes())
    return b,b"".join(p.wrap(body if i==sub else p.body) for i,p in enumerate(parts))


def slots(arc,medium,renderer):
    # Maintain all four original slot lengths. ASCII, icons and Czech glyph data stay in place.
    for slot,height in enumerate((24,12,18,24)):
        font=bytearray(arc.fonts[slot].body)
        start=max((i[0]+(i[1].width*height+3)//4 for i in
                   (p1.single(font,slot,x) for x in range(32,256) if x not in medium.values()) if i),default=904)
        # Unused descriptors may also point into the original EU extension area.
        protected=set(range(128,256))-set(medium.values())
        if start+len(medium)*height*height//4>len(font):
            start=max(i[0]+(i[1].width*height+3)//4 for i in
                      (p1.single(font,slot,x) for x in range(32,128)) if i)
        occupied=set()
        for x in protected:
            if (i:=p1.single(font,slot,x)):
                occupied.update(range(i[0],i[0]+(i[1].width*height+3)//4))
        pos=start
        for ch,n in medium.items():
            mask=p1.pixels(renderer.render(ch)).resize((height,height),Image.Resampling.NEAREST)
            data=bytes((a//85<<6)|(b//85<<4)|(c//85<<2)|(d//85) for a,b,c,d in zip(*[iter(mask.tobytes())]*4))
            while (over:=occupied.intersection(range(pos,pos+len(data)))):
                pos=max(over)+1
            p1.require(pos+len(data)<=len(font),f"slot {slot} too full")
            struct.pack_into("<I",font,8+4*(n-32),((height-1)<<20)|(pos-904))
            font[pos:pos+len(data)]=data
            pos+=len(data)
            assert p1.single(font,slot,n)[1].tobytes()==mask.tobytes()
        for n in (*range(32,128),*protected):
            old=p1.single(arc.fonts[slot].body,slot,n)
            if old:
                assert old[1].tobytes()==p1.single(font,slot,n)[1].tobytes()
        yield bytes(font)
