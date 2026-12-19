#!/usr/bin/env python3
"""Read-only Ubuntu Lab dashboard. Use --follow for the current web-demo.sh session."""
import argparse, json, os, re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from observer import Watch

TEMPLATE = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
RX = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) (OK|WARN|ERROR) ([a-z_]+)(?: (.*))?$")
def rows(log):
    if log.is_symlink() or not log.is_file(): raise FileNotFoundError("Missing or unsafe events.log")
    with log.open("rb") as file:
        end=file.seek(0,2)
        start=max(0,end-256*1024)
        file.seek(start)
        if start: file.readline(4096)
        lines=file.read(256*1024).decode("utf-8","replace").splitlines()[-300:]
    result=[]
    for line in lines:
        m=RX.fullmatch(line)
        if not m: continue
        when,level,task,detail=m.groups()
        detail=detail or ""
        values=dict(re.findall(r"([a-z][a-z0-9_]*)=([^ ]+)",detail))
        if "alerts=" in detail: values["alerts"]=detail.split("alerts=",1)[1]
        result.append(dict(time=when,level=level,task=task,fields=values,detail=detail[:320]))
    return result

def serialize(data):
    # Text from log entries remains inert inside the inline script.
    return json.dumps(data,ensure_ascii=True,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")

def render(view, live=False):
    return TEMPLATE.replace("/*__LIVE__*/false","true" if live else "false").replace("/*__VIEW__*/null",serialize(view))

def page(source,live=False, gallery=False):
    if gallery:
        old=Path(__file__).with_name("gallery-log.html").read_text(encoding="utf-8")
        return old.replace("/*__LOG__*/[]",serialize(rows(source)))
    return render(dict(mode="log",events=rows(source),points=[],archives=[]),live)

def service(source,port):
    class LocalServer(ThreadingHTTPServer):
        watch=None
        def server_close(self):
            if self.watch:
                self.watch.close()
            super().server_close()
    class UI(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            if self.headers.get("Host") not in ("localhost:"+str(self.server.server_port),"127.0.0.1:"+str(self.server.server_port)):
                return self.send_error(403)
            try:
                view=self.server.watch.view
                if self.path=="/": body=render(view,True); mime="text/html"
                elif self.path=="/data.json": body=serialize(rows(source) if source else view["events"]);mime="application/json"
                elif self.path=="/status.json": body=serialize(view);mime="application/json"
                elif self.path=="/snapshot.html": body=render(view);mime="text/html"
                elif self.path=="/simulation.html":
                    body=(Path(__file__).resolve().parent/"mo-phong"/"Tai-nguyen.html").read_text(encoding="utf-8")
                    mime="text/html"
                else: return self.send_error(404)
            except OSError: return self.send_error(503)
            data=body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type",mime+"; charset=utf-8")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            if self.path=="/snapshot.html":
                self.send_header("Content-Disposition",'attachment; filename="Ubuntu-Lab-Snapshot.html"')
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.end_headers()
            try: self.wfile.write(data)
            except (ConnectionResetError,BrokenPipeError): pass
    server=LocalServer(("127.0.0.1",port),UI)
    try:
        server.watch=Watch(rows, source.absolute() if source else None)
    except BaseException:
        server.server_close()
        raise
    return server

if __name__=="__main__":
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    choose=ap.add_mutually_exclusive_group()
    choose.add_argument("--log",type=Path,default=Path(os.environ.get("LAB_HOME",str(Path.home()/"ubuntu-lab-data")))/"events.log")
    choose.add_argument("--follow",action="store_true",help="Tự nhận phiên web-demo.sh mới nhất trong dự án này")
    ap.add_argument("--export",type=Path,metavar="NEW.html")
    ap.add_argument("--port",type=int,default=8765)
    a=ap.parse_args()
    if a.follow and a.export: ap.error("Dùng nút tải bản ghi trong chế độ --follow")
    if not a.follow and (not a.log.is_file() or a.log.is_symlink()): ap.error("Dùng --follow hoặc --log evidence/incident.log")
    if a.export:
        html=page(a.log)
        with a.export.open("x",encoding="utf-8",newline="\n") as file: file.write(html)
        print("OK",a.export.name)
    else:
        with service(None if a.follow else a.log,a.port) as http:
            print(f"http://127.0.0.1:{http.server_port}/   Ctrl+C để dừng",flush=True)
            try: http.serve_forever()
            except KeyboardInterrupt: pass
