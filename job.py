#!/usr/bin/env python3
"""Run a lab job and emit a notice on each change in alert status.
Default: local dry run. Only --telegram /absolute/secret.json enables a network request.
"""
import argparse, datetime, fcntl, http.client, json, os, re, stat, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%FT%TZ")

def send_message(path, text):
    # No redirects, proxies, token on command line, or secrets in the log.
    if not path.is_absolute() or path.is_symlink(): raise ValueError("invalid configuration path")
    with path.open("r",encoding="utf8") as src:
        meta=os.fstat(src.fileno())
        if (meta.st_uid != os.getuid() or meta.st_mode & 0o077 or not stat.S_ISREG(meta.st_mode)
                or meta.st_size > 4096): raise ValueError("invalid permissions")
        cfg=json.load(src)
    token=cfg["token"]
    chat=str(cfg["chat_id"])
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]{20,}",token) or not re.fullmatch(r"-?\d+",chat):
        raise ValueError("invalid bot or destination")
    conn=http.client.HTTPSConnection("api.telegram.org",timeout=6)
    try:
        body=json.dumps({"chat_id":chat,"text":text}).encode()
        conn.request("POST",f"/bot{token}/sendMessage",body,{"Content-Type":"application/json"})
        reply=conn.getresponse()
        if reply.status != 200 or json.loads(reply.read(65536)).get("ok") is not True:
            raise ValueError("send failed")
    finally:
        conn.close()

def describe(job,code,output):
    if code==0: return "OK"
    if job=="monitor" and code==2:
        found=re.search(r"alerts=([A-Z_ ]+)",output)
        if found: return found.group(1).strip()
    return f"ERROR_{code}"

def notice(root,job,status,credentials=None):
    channel="telegram" if credentials is not None else "local"
    state=root/f".{channel}-{job}.status"
    with (root/f".{job}.notify.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        last=state.read_text("utf8").strip() if state.is_file() else "OK"
        if last==status:
            print(f"NO_CHANGE {job} {status}")
            return
        phrase="Đã phục hồi" if status=="OK" else "Cảnh báo"
        content=f"Ubuntu Lab | {job} | {phrase} | {status} | {timestamp()}"
        if credentials is not None: send_message(credentials,content)
        # Advance state only after a successful delivery or an explicit dry run.
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            temp=Path(tmp)/"status"
            temp.write_text(status+"\n",encoding="utf8")
            temp.replace(state)
        tag="SENT" if credentials is not None else "DRY_RUN"
        level="OK" if status=="OK" else "WARN"
        line=f"{timestamp()} {level} notice job={job} mode={tag} status={status}"
        with (root/"events.log").open("a",encoding="utf8") as fp: fp.write(line+"\n")
        print(line)

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",choices=["backup","monitor"])
    p.add_argument("--vault",type=Path,help="Existing secondary vault, backup only")
    p.add_argument("--telegram",type=Path,help="Explicitly opt in with an absolute, private configuration file")
    a=p.parse_args()
    if a.vault and a.job!="backup": p.error("--vault requires backup")
    root=Path(os.environ.get("LAB_HOME",str(Path.home()/"ubuntu-lab-data")))
    if not root.is_absolute() or root.is_symlink() or not root.is_dir() or root.stat().st_uid!=os.getuid():
        return 64
    if (root/".lab").is_symlink() or not (root/".lab").is_file() or (root/".lab").read_bytes()!=b"ubuntu-lab-v1\n":
        return 64
    cmd=subprocess.run(["bash",HERE/"lab.sh",a.job],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       text=True,encoding="utf8",errors="replace")
    print(cmd.stdout,end="",flush=True)
    rc=cmd.returncode
    status=describe(a.job,rc,cmd.stdout)
    if not rc and a.vault:
        snap=re.search(r" OK backup id=(snap-\d{8}T\d{15}Z) ",cmd.stdout)
        if not snap: return 1
        rc=subprocess.run([sys.executable,HERE/"mirror.py","push",a.vault,snap.group(1)]).returncode
        if rc:
            status="MIRROR_FAILED"
            with (root/"events.log").open("a") as fp:fp.write(f"{timestamp()} ERROR mirror_push rc={rc}\n")
    try:
        notice(root,a.job,status,a.telegram)
    except Exception:
        print("ERROR notice_failed; state retained",file=sys.stderr)
        with (root/"events.log").open("a") as fp:fp.write(f"{timestamp()} ERROR notice job={a.job} rc=1\n")
        return rc if rc not in (0,2) else 1
    return rc

if __name__=="__main__":
    sys.exit(main())
