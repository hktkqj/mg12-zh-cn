"""No game files, Steam, network or display needed."""
from pathlib import Path
import hashlib
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from mgraw import BE16, BE32, Archive, GAMES, TOKEN, chunks
from delta import MAGIC, OP, INSERT, apply, make_delta
import terminology as terms
from pages import pages
from glyphs import Renderer
from title_fix import small_font
from package import NAME, VERSION, installer_files, make_zip, verify_release
from mgraw import DATA, as_json, load_json, sha


def chunk(body):
    return BE32.pack(0x80000000 | len(body))+body


def synthetic(layout, first):
    # A minimal valid container with no original game material.
    blocks=[chunk(b"constant")]*layout.blocks
    groups=[chunk(b"")]*layout.group_count
    def row(s):
        return (b"\x03" if layout.game=="mg1" else b"")+BE16.pack(len(s))+s
    groups[layout.text_groups[0]]=chunk(row(first)+row(b"unchanged"))
    blocks[layout.text]=chunk(b"".join(groups))
    blocks[layout.font]=chunk(chunk(b"f")*5)
    return chunk(b"".join(blocks))


class Tests(unittest.TestCase):
    def test_raw(self):
        for layout in GAMES.values():
            s=synthetic(layout,b"first")
            a=Archive(layout,s)
            self.assertEqual(a.rebuild(a.project()),s)
            self.assertEqual(a.root.flags,0x80000000)
            self.assertEqual(s[a.records[0].offset:][:5],b"first")
            with self.assertRaises(ValueError):chunks(s[:-1])

    def test_delta(self):
        for layout in GAMES.values():
            source=synthetic(layout,b"first line")
            new=synthetic(layout,b"a longer first line")
            patch=make_delta(layout,source,new)
            self.assertEqual(apply(source,patch,len(new)),new)
            self.assertNotIn(b"unchanged",patch)

    def test_invalid_delta(self):
        for bad in (b"",MAGIC+b"x",MAGIC+OP.pack(0,0),MAGIC+OP.pack(0,2),
                    MAGIC+OP.pack(9,1),MAGIC+OP.pack(INSERT,1)):
            with self.assertRaises(ValueError):apply(b"a",bad,1)

    def test_release(self):
        files = installer_files()
        originals = load_json(DATA/"originals.json")
        games = {}
        for game in GAMES:
            patch = MAGIC + OP.pack(INSERT, 1) + b"x"
            files[game+".mgdelta"] = patch
            games[game] = dict(en=originals[game]["en"], zh=sha(b"x"), patch=sha(patch), size=1)
        files["manifest.json"] = as_json(dict(version=VERSION, appid=2131680, games=games))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/NAME
            def write(members):
                path.write_bytes(make_zip(members))
                digest = sha(path.read_bytes())
                Path(str(path)+".sha256").write_bytes(f"{digest}  {NAME}\n".encode())
                return digest
            digest = write(files)
            self.assertEqual(verify_release(path), digest)
            path.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "checksum"):
                verify_release(path)
            for name in ("Manage.ps1", "mg2.mgdelta"):
                write({**files, name: files[name]+b"changed"})
                with self.assertRaises(ValueError):
                    verify_release(path)
            with self.assertRaisesRegex(ValueError, "unexpected file"):
                make_zip({**files, "debug.raw": b"dummy"})

    def test_ranks(self):
        matcher=terms.matcher(terms.load_terms())
        self.assertEqual(matcher(dict(id="mg2.23.010",en="BIG BOSS")),["评级/BIG BOSS"])
        self.assertEqual(matcher(dict(id="mg2.23.018",en="BIG BOSS")),["核心专名/Big Boss"])

    def test_control_pages(self):
        s="Test\\r\\3: \nA|4\\w \\W\\r\\1\nB\\w"
        self.assertEqual(TOKEN.findall(s),[r"\r",r"\3","|4",r"\w",r"\W",r"\r",r"\1",r"\w"])
        self.assertEqual([(n,x) for n,m,x in pages({"en":s})],[(0,"A|4"),(2,"B")])

    def test_fonts(self):
        self.assertEqual(len(Renderer("fusion").render("开")),144)
        self.assertEqual(small_font({"开"})["开"].size,(8,8))
        for size,want in ((8,"c33c77d62ef0ca686055a2b731d37495c07df555f800cf0da48c8292b9bbdf8a"),
                          (12,"ee48b20a23b8df1d9243322105ec44906d2635036ca7a4395a3f3be6b6375a5e")):
            self.assertEqual(hashlib.sha256((ROOT/f"fonts/{size}.woff").read_bytes()).hexdigest(),want)


if __name__=="__main__":
    unittest.main()
