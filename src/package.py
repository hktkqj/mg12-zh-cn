"""Produce a deterministic, allowlisted player ZIP from the user's own Steam files."""
import argparse
import os
import json
import io
import re
import zipfile
from pathlib import Path

from delta import MAGIC, apply, make_delta
from mgraw import DATA, GAMES, as_json, load_json, require, sha

ROOT = Path(__file__).resolve().parent.parent
VERSION = "v0.1.0-rc.2"
NAME = f"MG12-ZH-CN-{VERSION}-steam20367927.zip"
FILES = {
    "README.md": "installer/README.md",
    "Start.cmd": "installer/Start.cmd",
    "Manage.ps1": "installer/Manage.ps1",
    "NOTICE.md": "NOTICE.md",
    "LICENSE": "LICENSE",
    "licenses/FusionPixel-12.txt": "licenses/FusionPixel-12.txt",
    "licenses/FusionPixel-8.txt": "licenses/FusionPixel-8.txt",
}
MEMBERS = {"MG12-ZH/" + name for name in (*FILES,"mg1.mgdelta","mg2.mgdelta","manifest.json")}


def installer_files():
    files = {dest:(ROOT/src).read_bytes() for dest,src in FILES.items()}
    files["README.md"] = files["README.md"].replace(b"(../NOTICE.md)", b"(NOTICE.md)")
    files["Start.cmd"] = files["Start.cmd"].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    return files


def player_files():
    from build import assemble, ARCS
    from proof import metrics
    from mgraw import Archive
    blobs = assemble()
    report = json.loads(blobs["manifest.json"])
    files = installer_files()
    manifest = dict(version=VERSION, appid=2131680, build=20367927, games={})
    for game,layout in GAMES.items():
        original = ARCS[game][0]
        source = original.root.wrap(original.root.body)
        require(sha(source)==original.sha256, "source mismatch")
        require(original.rebuild(original.project())==source, "round-trip failure")
        data = blobs[f"{game}/english.raw"]
        info = report["games"][game]
        print(game,metrics(Archive(layout,data),info))
        patch = make_delta(layout,source,data)
        require(apply(source,patch,len(data))==data,"patch differs from rebuilt RAW")
        require(len(patch)<len(source)//4,"unexpectedly large delta")
        print(game,"delta",len(patch),"bytes")
        files[game+".mgdelta"] = patch
        manifest["games"][game] = dict(en=sha(source),zh=sha(data),patch=sha(patch),
                                       size=len(data),edits=info["edited"])
    files["manifest.json"] = as_json(manifest)
    return files


def make_zip(files):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for name,data in sorted(files.items()):
            entry=zipfile.ZipInfo("MG12-ZH/"+name,(2026,12,25,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644 << 16
            z.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(io.BytesIO(out.getvalue())) as z:
        require(set(z.namelist())==MEMBERS and len(z.namelist())==len(MEMBERS),"unexpected file")
        require(z.testzip() is None,"bad zip")
    return out.getvalue()


def verify_release(path):
    """Verify the two public assets without opening or extracting game files."""
    require(path.name == NAME, "ZIP name does not match the source version")
    digest = sha(path.read_bytes())
    require(Path(str(path)+".sha256").read_bytes() == f"{digest}  {NAME}\n".encode(),
            "ZIP checksum or filename mismatch")
    with zipfile.ZipFile(path) as z:
        require(len(z.infolist()) == len(MEMBERS) and set(z.namelist()) == MEMBERS,
                "unexpected or duplicate ZIP member")
        require(sum(i.file_size for i in z.infolist()) <= 8*1024*1024, "oversized package")
        for name, content in installer_files().items():
            require(z.read("MG12-ZH/"+name) == content, f"file differs from source: {name}")
        raw = z.read("MG12-ZH/manifest.json")
        manifest = json.loads(raw)
        require(raw == as_json(manifest) and manifest["version"] == VERSION
                and manifest["appid"] == 2131680 and set(manifest["games"]) == set(GAMES),
                "invalid release manifest")
        originals = load_json(DATA/"originals.json")
        for game, info in manifest["games"].items():
            patch = z.read(f"MG12-ZH/{game}.mgdelta")
            require(info["en"] == originals[game]["en"] and patch.startswith(MAGIC)
                    and info["patch"] == sha(patch) and re.fullmatch("[0-9a-f]{64}", info["zh"])
                    and 0 < info["size"] <= 8*1024*1024, f"invalid {game} patch or metadata")
    return digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--game",type=Path,help="Steam game root")
    mode.add_argument("--verify",type=Path,help="Check a release ZIP and its .sha256 without game files")
    parser.add_argument("--originals",type=Path,help="English originals under mg1/ and mg2/")
    parser.add_argument("--out",type=Path,default=ROOT/"dist")
    args=parser.parse_args()
    if args.verify:
        print(NAME, verify_release(args.verify))
        return
    os.environ["MG12_GAME"]=str(args.game.resolve(strict=True))
    if args.originals:
        os.environ["MG12_ORIGINALS"]=str(args.originals.resolve(strict=True))
    else:
        os.environ.pop("MG12_ORIGINALS",None)
    zipdata=make_zip(player_files())
    args.out.mkdir(parents=True,exist_ok=True)
    digest=sha(zipdata)
    for filename,content in [(NAME,zipdata),(NAME+".sha256",f"{digest}  {NAME}\n".encode())]:
        dest=args.out/filename
        if dest.is_file() and dest.read_bytes()==content:
            continue
        with dest.open("xb") as fp:
            fp.write(content)
    print(NAME, len(zipdata), digest)


if __name__=="__main__":
    main()
