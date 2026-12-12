#!/usr/bin/env python3
"""Publish verified archives to a second filesystem or import into a fresh lab."""
import argparse, datetime, fcntl, hashlib, os, re, shutil, sys, tempfile
from pathlib import Path

os.umask(0o077)
RE = re.compile(r"snap-\d{8}T\d{15}Z",re.ASCII)
TOKEN = "ubuntu-lab-mirror-v1\n"
FILES = {"SHA256SUMS","data.tar.gz"}

def require(test, why):
    if not test: raise ValueError(why)

def checked(p):
    require(p.is_dir() and not p.is_symlink() and {i.name for i in p.iterdir()}==FILES,"bad_layout")
    h = p/"SHA256SUMS"
    for name in FILES:
        f=p/name
        require(f.is_file() and not f.is_symlink(),"bad_entry")
    require(h.stat().st_size==78,"bad_checksum_file")
    with (p/"data.tar.gz").open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    require(h.read_bytes()==(digest+"  data.tar.gz\n").encode("ascii"),"checksum")
    return digest

def publish(a,b,id_):
    require(bool(RE.fullmatch(id_)),"bad_id")
    source=a/id_
    target=b/id_
    original=checked(source)
    if target.exists() or target.is_symlink():
        require(checked(target)==original,"conflict")
        return "unchanged"
    with tempfile.TemporaryDirectory(prefix=".stage-",dir=b) as d:
        tmp=Path(d)/"archive"
        tmp.mkdir(mode=0o700)
        for name in sorted(FILES):
            with (source/name).open("rb") as src,(tmp/name).open("xb") as dst:
                shutil.copyfileobj(src,dst)
                dst.flush()
                os.fsync(dst.fileno())
            shutil.copystat(source/name,tmp/name)
        require(checked(tmp)==original,"copy_mismatch")
        require(not target.exists() and not target.is_symlink(),"conflict")
        tmp.rename(target)
    return "published"

def operate(args):
    home=Path(os.environ.get("LAB_HOME",str(Path.home()/"ubuntu-lab-data")))
    mirror=args.vault.expanduser()
    require(home.is_absolute() and mirror.is_absolute(),"absolute_paths_required")
    require(not mirror.is_symlink() and not home.is_symlink(),"link")
    lab=home.resolve(strict=True)
    vault=mirror.resolve()
    repo=lab/"repo"
    require(lab.owner() and lab.stat().st_uid==os.getuid() and (lab/".lab").read_text()=="ubuntu-lab-v1\n","invalid_lab")
    require(repo.is_dir() and not repo.is_symlink(),"invalid_repo")
    require(not (vault.is_relative_to(lab) or lab.is_relative_to(vault)),"nested_vault")
    require(vault.parent.stat().st_dev != repo.stat().st_dev if args.action=="init" else vault.stat().st_dev != repo.stat().st_dev, "same_filesystem")
    marker=vault/".ulab-mirror"
    if args.action=="init":
        require(not args.id,"unexpected_id")
        vault.mkdir(mode=0o700)
        with marker.open("x") as f: f.write(TOKEN)
        print("OK mirror initialized separate_filesystem=yes")
        return
    require(vault.is_dir() and marker.is_file() and not marker.is_symlink() and marker.read_text()==TOKEN,"invalid_vault")
    require(vault.stat().st_uid==os.getuid() and vault.stat().st_mode & 0o077 == 0,"vault_permissions")
    with (lab/".lock").open("a") as l,(vault/".lock").open("a") as v:
        fcntl.flock(l,fcntl.LOCK_EX)
        fcntl.flock(v,fcntl.LOCK_EX)
        if args.action=="push":
            ids=sorted(d.name for d in repo.iterdir() if RE.fullmatch(d.name) and d.is_dir() and not d.is_symlink())
            require(ids,"no_snapshot")
            chosen=args.id or ids[-1]
            state=publish(repo,vault,chosen)
        elif args.action=="list":
            require(not args.id,"unexpected_id")
            for path in sorted(vault.iterdir()):
                if RE.fullmatch(path.name): print(path.name,checked(path))
            return
        else:
            require(args.id,"missing_id")
            chosen=args.id
            state=publish(vault,repo,chosen)
        stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%FT%TZ")
        msg=f"{stamp} OK mirror_{args.action} id={chosen} state={state}"
        print(msg)
        with (lab/"events.log").open("a",encoding="utf-8") as log: log.write(msg+"\n")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["init","push","list","pull"])
    parser.add_argument("vault",type=Path,help="Absolute path on an independent filesystem")
    parser.add_argument("id",nargs="?")
    try: operate(parser.parse_args())
    except (ValueError,OSError,KeyError) as err:
        print("ERROR mirror",err if isinstance(err,ValueError) else type(err).__name__,file=sys.stderr)
        sys.exit(1)
