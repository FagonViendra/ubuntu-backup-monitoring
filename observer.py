"""Read-only observation of this project's local, unprivileged Nginx demo."""
import collections
import hashlib
import http.client
import os
from pathlib import Path
import re
import stat
import threading
import time
from simulate import web_snapshot

HOME = Path(__file__).resolve().parent
SNAP = re.compile(r"snap-\d{8}T\d{6,18}Z")
DIR = re.compile(r"ulab-web\.[a-zA-Z0-9]{8}")


def owned(path, directory=False):
    s = path.lstat()
    return s.st_uid == os.getuid() and (stat.S_ISDIR if directory else stat.S_ISREG)(s.st_mode)


def active(folder, local=True):
    """A leftover events.log is not proof that a server is running."""
    try:
        if folder.parent != Path("/tmp") or not DIR.fullmatch(folder.name):
            return
        if not owned(folder, True) or not owned(folder/"lab", True):
            return
        log = folder/"lab/events.log"
        cfg, pidfile = folder/"nginx.conf", folder/"nginx.pid"
        if not all(owned(p) for p in (log, cfg, pidfile)):
            return
        pid = int(pidfile.read_text().strip())
        proc = Path("/proc")/str(pid)
        if not owned(proc, True) or (proc/"comm").read_text().strip() != "nginx":
            return
        args = (proc/"cmdline").read_bytes().replace(b"\0", b" ")
        if str(cfg).encode() not in args:
            return
        ppid = int(re.search(r"^PPid:\s+(\d+)", (proc/"status").read_text(), re.M)[1])
        parent = Path("/proc")/str(ppid)
        cmd = (parent/"cmdline").read_bytes().split(b"\0")
        scripts = [Path(os.fsdecode(s)) for s in cmd if s and s.endswith(b"web-demo.sh")]
        if not scripts or (local and (parent/"cwd"/scripts[0]).resolve() != HOME/"web-demo.sh"):
            return
        match = re.search(r"^\s*listen 127\.0\.0\.1:(\d+);",cfg.read_text(),re.M)
        if not match or not 0 < int(match[1]) < 65536:
            return
        return (pidfile.stat().st_mtime_ns, log, int(match[1]), pid, b"--step" in cmd)
    except (OSError, ValueError, TypeError, RuntimeError):
        return


def presentation_step(folder):
    """Only a web-demo's private step marker can select a synthetic panel."""
    try:
        marker = folder / "demo-step"
        if not owned(marker) or marker.stat().st_size > 256:
            return None
        match = re.fullmatch(r"([1-7])/([47]) ([^\r\n]{1,96})\n", marker.read_text(encoding="utf-8"))
        if not match or int(match[1]) > int(match[2]):
            return None
        number = int(match[1])
        result = dict(number=number, total=int(match[2]), title=match[3])
        if number > 4:
            result["simulation"] = web_snapshot(number)
        return result
    except (OSError, ValueError):
        return None


def newest():
    demos = (active(path) for path in Path("/tmp").glob("ulab-web.????????"))
    return max((d for d in demos if d), default=None)


def measurements(previous, root):
    cpu = ram = disk = ticks = None
    try:
        n = list(map(int, Path("/proc/stat").read_text().splitlines()[0].split()[1:9]))
        ticks = (sum(n), n[3] + n[4])
        if previous and ticks[0] > previous[0]:
            value = 100 * (1 - (ticks[1]-previous[1])/(ticks[0]-previous[0]))
            if 0 <= value <= 100:
                cpu = round(value,2)
        mem = dict(re.findall(r"^(MemTotal|MemAvailable):\s+(\d+)",Path("/proc/meminfo").read_text(),re.M))
        ram = round(100*(1-int(mem["MemAvailable"])/int(mem["MemTotal"])),2)
        s = os.statvfs(root)
        used = s.f_blocks - s.f_bfree
        disk = round(100*used/(used+s.f_bavail),2)
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        pass
    return ticks, cpu, ram, disk


def get_page(port):
    start = time.monotonic()
    conn = http.client.HTTPConnection("127.0.0.1",port,timeout=0.85)
    try:
        conn.request("GET","/index.html",headers={"Connection":"close"})
        res = conn.getresponse()
        buf = res.read(4*1024*1024+1)
        ms = round((time.monotonic()-start)*1000,2)
        sha = hashlib.sha256(buf).hexdigest() if res.status==200 and len(buf)<=4*1024*1024 else None
        return res.status, ms, sha
    except (OSError,http.client.HTTPException):
        return 0,None,None
    finally:
        conn.close()


def archive(root, name):
    result = dict(id=name, valid=None, size=None, expected=None, actual=None)
    try:
        if not SNAP.fullmatch(name) or not owned(root,True) or not owned(root/name,True):
            return result
        file, mark = root/name/"data.tar.gz", root/name/"SHA256SUMS"
        if not owned(file) or not owned(mark) or mark.stat().st_size > 128:
            return result
        result["size"] = file.stat().st_size
        token = re.fullmatch(rb"([a-f0-9]{64})  data\.tar\.gz\n",mark.read_bytes())
        if not token or result["size"] > 16*1024*1024:
            return result
        result["expected"] = token[1].decode("ascii")
        with file.open("rb") as f:
            result["actual"] = hashlib.file_digest(f,"sha256").hexdigest()
        result["valid"] = result["expected"] == result["actual"]
    except OSError:
        pass
    return result


class Watch:
    """A single sampler is shared by all browser tabs. Time is Unix milliseconds."""
    def __init__(self, parse, log=None):
        self.parse, self.log = parse, log
        self.stop = threading.Event()
        self.previous = self.key = None
        self.latest = 0
        self.points = collections.deque(maxlen=901)
        self.view = dict(mode="waiting",events=[],points=[],archives=[])
        self.tick()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        deadline = time.monotonic()
        while not self.stop.is_set():
            deadline = max(deadline+1,time.monotonic())
            if self.stop.wait(max(0,deadline-time.monotonic())):
                return
            try:
                self.tick()
            except (OSError, ValueError, RuntimeError) as e:
                self.view = dict(self.view, mode="paused", reason=type(e).__name__)

    def tick(self):
        target = newest() if self.log is None else active(self.log.parent.parent,False)
        if target and self.log is not None and target[1] != self.log:
            target = None
        if not target or target[0] < self.latest:
            if self.log is not None and self.log.is_file() and self.key is None:
                self.view = dict(mode="log",events=self.parse(self.log),points=[],archives=[])
            elif self.key is not None:
                self.view = dict(self.view, mode="ended")
            return
        created, log, port, pid, stepped = target
        self.latest = created
        key = str(created)+"-"+str(pid)
        if key != self.key:
            self.key, self.previous = key, None
            self.points.clear()
        now = int(time.time()*1000)
        self.previous,cpu,ram,disk = measurements(self.previous,log.parent)
        code,latency,sha = get_page(port)
        events = self.parse(log)
        names = [e["fields"]["id"] for e in events
                 if e["task"]=="backup" and e["level"]=="OK" and "id" in e["fields"]]
        backups = [archive(log.parent/"repo",name) for name in names[:2]]
        checks = [b["valid"] for b in backups] + [None,None]
        self.points.append([now,code,latency,cpu,ram,disk,checks[0],checks[1]])
        self.view = dict(mode="live",session=key,port=port,stepped=stepped,stamp=now,
                         presentation=presentation_step(log.parent.parent) if stepped else None,
                         sha=sha,events=events,archives=backups,points=list(self.points))

    def close(self):
        self.stop.set()
        self.thread.join(2)
