"""Offline full localization pack for Steam 20367927, built only from verified local files."""
import re
import p1
import terminology as t
from compose import ARCS, CZ, CZ_IDS, compose, terms, match
from pages import SPLIT
from mgraw import DATA
import menus
from mgraw import BE16, Archive
from fonts import double_map, glyph

class Renderer(p1.Renderer):
    def render(self,ch):
        if ch=="∞":
            return p1.pack(glyph(ARCS["mg1"][0].fonts[4].body,0))
        return super().render(ch)


def encode(text,kind,wide,tiles,medium):
    if kind=="wide":
        return b"".join(bytes([ord(c)]) if ord(c)<128 else bytes([CZ[c]]) if c in CZ
                        else BE16.pack(wide[c]) for c in text)
    code=tiles if kind=="tile" else medium
    return bytes(ord(c) if ord(c)<128 else code[c] for c in text)


def readback(raw,kind,inverses):
    out=[]
    pos=0
    while pos<len(raw):
        c=raw[pos]
        pos+=1
        if c<128:
            out.append(chr(c))
        elif kind=="wide" and not 160<=c<=223:
            out.append(inverses[kind][c*256+raw[pos]])
            pos+=1
        elif kind=="wide":
            out.append(bytes([c]).decode("cp932"))
        else:
            out.append(inverses[kind][c])
    return "".join(out)


def evidence(game,doc,paths):
    for row in doc["records"]:
        rid=row["id"]
        zh=row['zh']
        if not zh:
            assert paths[rid]=="original"
            continue
        # Semantic checks complement the byte-level checks below.
        en=p1.TOKEN.sub("",row["en"])
        plain=p1.TOKEN.sub("",zh)
        for term in re.findall(r"\d{1,3}\.\d+|[NF]\d{3}",en):
            assert term in plain,(rid,term)
        for key in match(row):
            term=terms[key]
            if term["status"] in ("确认","原样"):
                body=plain.replace("\n","")
                if rid=="mg2.20.017":
                    body=body.replace("Metal……Gear","Metal Gear")
                assert term["zh"] in body,(rid,key)
        if rid in CZ_IDS:
            assert [c for c in en if c in CZ]==[c for c in plain if c in CZ]
            for orig,new in zip(SPLIT.split(row["en"])[::2],SPLIT.split(zh)[::2]):
                if orig.strip() and "What's he saying" not in orig:
                    assert orig.split("\n",1)[1].split()==new.split("\n",1)[1].split()
        if rid=="mg2.14.006":
            assert "HELP! WIS. OhIO\nKIO MARV" in zh
        if rid in t.BRIEF:
            assert zh.count('Metal Gear')==2 and "大首领" not in zh and "合金装备" not in zh
        if row['en'].startswith('Picked up'):
            assert zh==t.pickup(row,t.translation_map(terms))


def build_game(game,doc,paths,wide,renderer):
    arc=ARCS[game][0]
    changes=p1.edits(doc,p1.make_project(*ARCS[game]))
    evidence(game,doc,paths)
    sets={kind:{rid:s for rid,s in changes.items() if paths[rid]==kind}
          for kind in ("wide","tile","compact")}
    tiles,medium=menus.palette(arc,game,sets["tile"],sets["compact"])
    bankno,bank=menus.tile_bank(arc,game,tiles)
    slots=list(menus.slots(arc,medium,renderer))
    used={c for s in sets["wide"].values() for c in s if ord(c)>127 and c not in CZ}
    font,indices=p1.extend(arc.fonts[4].body,used,wide,renderer)
    slots.append(font)
    groups={g:bytearray() for g in arc.layout.text_groups}
    stats=[]
    for rec in arc.records:
        rid=rec.id
        data=rec.raw
        if rid in changes:
            kind=paths[rid]
            text=changes[rid]
            data=encode(text,kind,wide,tiles,medium)
            if kind=="tile":
                assert len(data)<=len(rec.raw) and len(data)-len(data.lstrip())==len(rec.raw)-len(rec.raw.lstrip()),rid
            length=max(len(x) for x in data.split(b"\n"))
            assert len(data)<=arc.layout.max_bytes and (game!="mg2" or length<=47),(rid,length)
            stats.append(dict(id=rid,mode=kind,length=len(data),line_bytes=length))
        groups[rec.group].extend(rec.flag+BE16.pack(len(data))+data)
    newblocks={bankno:bank,
               arc.layout.text:b"".join(ch.wrap(groups.get(i,ch.body)) for i,ch in enumerate(arc.groups)),
               arc.layout.font:b"".join(ch.wrap(body) for ch,body in zip(arc.fonts,slots,strict=True))}
    raw=arc.root.wrap(b"".join(ch.wrap(newblocks.get(i,ch.body)) for i,ch in enumerate(arc.blocks)))
    result=Archive(arc.layout,raw)
    assert arc.root.flags==result.root.flags
    for i,(left,right) in enumerate(zip(arc.blocks,result.blocks,strict=True)):
        assert left.flags==right.flags and right.body==newblocks.get(i,left.body)
    for i,(left,right) in enumerate(zip(arc.groups,result.groups,strict=True)):
        assert left.flags==right.flags and right.body==groups.get(i,left.body)
    inverse={k:{v:c for c,v in d.items()} for k,d in (("wide",wide),("compact",medium),("tile",tiles))}
    for old,new in zip(arc.records,result.records,strict=True):
        rid=old.id
        assert rid==new.id and old.flag==new.flag
        if rid not in changes:
            assert old.raw==new.raw
        else:
            s=readback(new.raw,paths[rid],inverse)
            assert s==changes[rid] and p1.TOKEN.findall(s)==p1.TOKEN.findall(old.raw.decode("cp932")),rid
    n,oldmap=double_map(arc.fonts[4].body)
    m,finalmap=double_map(result.fonts[4].body)
    assert n+len(used)==m and finalmap=={**oldmap,**{wide[ch]:idx for ch,idx in indices.items()}}
    assert font[p1.BASE:len(arc.fonts[4].body)]==arc.fonts[4].body[p1.BASE:]
    for c,idx in indices.items():
        assert p1.pack(glyph(result.fonts[4].body,idx))==renderer.render(c)
    for i in range(4):
        assert result.fonts[i].body==slots[i] and len(slots[i])==len(arc.fonts[i].body)
    return raw,dict(sha256=p1.sha(raw),original=arc.sha256,bytes=len(raw),glyphs=len(used),
                    edited=len(changes),records=len(arc.records),modes={k:len(d) for k,d in sets.items()},
                    tile=tiles,compact=medium,stats=stats)


def assemble():
    if not __debug__:
        raise RuntimeError("Run without -O to keep release checks enabled")
    docs,paths,pages=compose()
    assert max(n for n,_,_,_ in pages)<=4
    old=p1.load_json(DATA/"encoding.json")
    chars={c for doc in docs.values() for r in doc["records"] if paths[r["id"]]=="wide"
           for c in r["zh"] if ord(c)>127 and c not in CZ}
    wide,total=p1.allocate(ARCS,chars,old["codes"])
    renderer=Renderer("fusion")
    report=dict(build=20367927,pages=len(pages),capacity=total,font=renderer.meta,
                codes={c:f"{n:04X}" for c,n in wide.items()},games={})
    blobs={}
    for game,doc in docs.items():
        raw,info=build_game(game,doc,paths,wide,renderer)
        report["games"][game]=info
        blobs[game+"/english.raw"]=raw
        print(game,info["edited"],info["glyphs"],info["bytes"],info["sha256"],info["modes"])
    print("Codes",len(wide),"/",total,"MG2 pages",len(pages))
    blobs["manifest.json"]=p1.as_json(report)
    return blobs
