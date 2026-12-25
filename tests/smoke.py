"""Offline consumer acceptance test. Use only new isolated fixtures, never live targets."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from package import MEMBERS, NAME, ROOT
from mgraw import sha, require, load_json


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals",required=True,type=Path)
    p.add_argument("--work",required=True,type=Path,help="new test folder, never a game directory")
    p.add_argument("--zip",type=Path,default=ROOT/"dist"/NAME)
    args=p.parse_args()
    shell=shutil.which("pwsh")
    require(shell is not None,"PowerShell 7 required")
    require(sha(args.zip.read_bytes())==Path(str(args.zip)+".sha256").read_text().split()[0],"ZIP mismatch")
    root=args.work.resolve()/"Steam Library"/"steamapps"/"common"/"测试 MG and MG2"
    args.work.mkdir(parents=True,exist_ok=False)
    root.mkdir(parents=True)
    with zipfile.ZipFile(args.zip) as z:
        require(len(z.namelist())==len(MEMBERS) and set(z.namelist())==MEMBERS,"unexpected file list")
        z.extractall(root)
    pkg=root/"MG12-ZH"
    meta=load_json(pkg/"manifest.json")["games"]
    games=("mg1","mg2")
    target={g:root/f"fr/stage/{g}/cache/ovr_stm/ovr_eu/english.raw" for g in games}
    backups={g:root/f"_mg12zh/20367927/{g}/english.raw" for g in games}
    originals={g:(args.originals/g/"english.raw").read_bytes() for g in games}
    for g in games:
        require(sha(originals[g])==meta[g]["en"],g)
        target[g].parent.mkdir(parents=True)
        target[g].write_bytes(originals[g])
    def check(action,states,fail=False,auto=False):
        cmd=[shell,"-NoProfile","-NonInteractive","-File",str(pkg/"Manage.ps1"),"-Action",action]
        if not auto:
            cmd+=["-GameDir",str(root)]
        proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45)
        require((proc.returncode!=0)==fail,proc.stdout.decode("utf-8","replace"))
        for g,expected in zip(games,states,strict=True):
            right=meta[g].get(expected,expected)
            require(sha(target[g].read_bytes())==right,action+g)
        print(action, "rejected as expected" if fail else "OK",states)
    en=("en","en")
    zh=("zh","zh")
    check("Check",en,auto=True)
    require(not any(b.exists() for b in backups.values()),"Check created a backup")
    acf=root.parents[1]/"appmanifest_2131680.acf"
    acf.write_text('"buildid" "0"')
    check("Install",en,True)
    acf.write_text('"buildid" "20367927"')
    target["mg2"].write_bytes(b"unknown")
    check("Install",("en",sha(b"unknown")),True)
    target["mg2"].write_bytes(originals["mg2"])
    delta=pkg/"mg2.mgdelta"
    saved=delta.read_bytes()
    delta.write_bytes(saved[:-1])
    check("Install",en,True)
    delta.write_bytes(saved)
    check("Install",zh,auto=True)
    check("Install",zh)
    check("Check",zh)
    for g in games:
        require(backups[g].read_bytes()==originals[g],g+" backup")
    backups["mg2"].write_bytes(b"invalid backup")
    check("Restore",zh,True)
    backups["mg2"].write_bytes(originals["mg2"])
    check("Restore",en)
    check("Restore",en)
    require(not list(root.rglob("*.tmp")),"unexpected staging file")
    print("Both originals restored byte-for-byte. Keep fixtures private.")


if __name__=="__main__":
    main()
