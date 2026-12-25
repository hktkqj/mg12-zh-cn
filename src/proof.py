"""Read glyphs out of the final archives for a local proof sheet and verify visible lines."""
import re
from collections import Counter
import p1
import title_fix
from mgraw import BE16
from fonts import glyph
from PIL import Image,ImageDraw

def paint_line(arc,line,mode,slot=0):
    glyphs=[]
    font=arc.fonts[4].body
    game=arc.layout.game
    b,sub,*_=title_fix.TITLE[game]
    atlas=title_fix.chunks(arc.blocks[b].body)[sub].body if mode=="tile" else None
    pos=0
    while pos<len(line):
        code=line[pos]
        pos+=1
        if mode=="tile":
            if code==32:
                mask=Image.new("L",(8,8))
            else:
                ink=109 if game=="mg1" else 2
                mask=Image.frombytes("L",(8,8),bytes(255 if x==ink else 0 for x in title_fix.read_cell(atlas,game,code)))
        elif code==92:
            cmd=re.match(rb"(?:[BS]-?[0-9]+|.)",line[pos:])
            assert cmd
            pos+=len(cmd[0])
            continue
        elif code==124:
            # The actual button icon depends on the player's input device.
            pos+=1
            mask=Image.new("L",(24,24))
            ImageDraw.Draw(mask).rectangle((3,3,20,20),outline=255,width=2)
        elif mode=="wide" and code>=128 and not 160<=code<=223:
            number=code*256+line[pos]
            pos+=1
            idx=BE16.unpack_from(font,4+(number-32768)*2)[0]
            mask=glyph(font,idx)
        else:
            mask=p1.single(arc.fonts[slot].body,slot,code)[1]
        assert code==32 or mask.getbbox(),(game,code,line)
        glyphs.append(mask)
    return glyphs


def metrics(arc,info):
    modes={e['id']:e['mode'] for e in info['stats']}
    counts=Counter()
    widest=Counter()
    for r in arc.records:
        if r.id not in modes:continue
        mode=modes[r.id]
        for page in re.split(rb"\\[wW]|\n\n",r.raw):
            for line in page.split(b"\n"):
                for slot in (range(4) if mode=='compact' else [0]):
                    images=paint_line(arc,line,mode,slot)
                    w=sum(im.width for im in images)
                    cap=256 if mode=='tile' else 410
                    assert w<=cap,(r.id,w,line)
                    counts[mode]+=1
                    widest[mode]=max(widest[mode],w)
    return dict(lines=dict(counts),max_width=dict(widest))
