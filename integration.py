#!/usr/bin/env python3
"""12 integration cases. No elevated access, mounted drives or Telegram account needed."""
import contextlib, hashlib, http.client, os, json, subprocess, sys, tempfile, threading, time
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
import job, dashboard
HERE=Path(__file__).resolve().parent
os.umask(0o077)
counter=22
def check(ok,msg):
    global counter
    if not ok: raise AssertionError(msg)
    counter+=1
    print(f"PASS T{counter}  {msg}",flush=True)
def run(*argv,rc=0):
    cmd=["bash" if str(argv[0]).endswith(".sh") else sys.executable,HERE/argv[0],*argv[1:]]
    cp=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,text=True,encoding="utf8")
    if cp.returncode!=rc: raise RuntimeError(f"{Path(argv[0]).name}: {cp.returncode}, expected {rc}\n{cp.stdout}")
    return cp.stdout
def use(dest):
    env["LAB_HOME"]=str(dest)
    run("lab.sh","init")
def files(base):
    return {str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in base.rglob("*") if p.is_file()}
def probe(url,method="GET"):
    con=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=10)
    try:
        con.request(method,url)
        res=con.getresponse()
        return res.status,res.read()
    finally: con.close()
if __name__=="__main__":
    if Path("/tmp").stat().st_dev==Path("/dev/shm").stat().st_dev:
        sys.exit("Tests require /tmp and /dev/shm on separate filesystems.")
    env=os.environ.copy()
    for key in ("KEEP","RESERVE_MIB","MAX_AGE_H"): env.pop(key,None)
    env.update(CPU_LIMIT="100",RAM_LIMIT="100",DISK_LIMIT="100",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(dir="/tmp") as labtmp, tempfile.TemporaryDirectory(dir="/dev/shm") as shm:
        base=Path(labtmp)
        lab=base/"original"
        vault=Path(shm)/"replica"
        use(lab)
        initial=files(lab/"source")
        check("same_filesystem" in run("mirror.py","init",base/"same",rc=1) and not (base/"same").exists(),
              "Từ chối lập kho phụ trên cùng hệ thống tệp.")
        run("mirror.py","init",vault)
        run("job.py","backup","--vault",vault)
        idA=run("lab.sh","list").strip()
        data=files(lab/"repo"/idA)
        check(len(data)==2 and files(vault/idA)==data and idA in run("mirror.py","list",vault),
              "Sao chép trọn gói A từ /tmp sang /dev/shm và xác minh mã băm.")
        check("unchanged" in run("mirror.py","push",vault,idA) and files(vault/idA)==data,
              "Gửi lại cùng phiên bản giữ nguyên hai tệp.")
        # Keep A and B in separate seconds even during a WSL clock correction.
        time.sleep(1.1)
        run("lab.sh","backup")
        idB=run("lab.sh","list").splitlines()[-1]
        with (lab/"repo"/idB/"data.tar.gz").open("ab") as f:f.write(b"damaged")
        check("checksum" in run("mirror.py","push",vault,rc=1) and not (vault/idB).exists(),
              "Chặn bản B hỏng trước khi ghi kho phụ.")
        (lab/"repo").rename(lab/"hidden-repo")
        new=base/"recovery"
        use(new)
        run("mirror.py","pull",vault,idA)
        run("lab.sh","restore",idA,"verified")
        recovered=files(new/"recovered"/"verified")
        check(not (lab/"repo").exists() and len(recovered)==5 and recovered==initial,
              "Lấy lại đúng 5/5 tệp trong lab mới khi đường dẫn kho gốc không còn.")
        with (vault/idA/"data.tar.gz").open("ab") as f:f.write(b"bad")
        empty=base/"empty"
        use(empty)
        check("checksum" in run("mirror.py","pull",vault,idA,rc=1) and not (empty/"repo"/idA).exists(),
              "Từ chối nhập gói phụ đã thay đổi.")
        first=run("job.py","monitor",rc=2)
        repeat=run("job.py","monitor",rc=2)
        check("mode=DRY_RUN" in first and "NO_BACKUP" in first and "NO_CHANGE monitor" in repeat and
              (empty/"events.log").read_text().count("WARN notice")==1,
              "Chỉ ghi một cảnh báo khi hai lượt giám sát liên tiếp gặp kho trống.")
        run("lab.sh","backup")
        fixed=run("job.py","monitor")
        check("OK notice" in fixed and "status=OK" in fixed,"Ghi một thông báo phục hồi sau khi tạo bản hợp lệ.")
        secret=base/"cfg.json"
        secret.write_text(json.dumps({"token":"1:"+"x"*26,"chat_id":"-123"}))
        secret.chmod(0o640)
        blocked=False
        with patch.object(job.http.client,"HTTPSConnection") as fake:
            try:job.send_message(secret,"test")
            except ValueError:blocked=True
            check(blocked and not fake.called,"Từ chối tệp thiết lập có quyền đọc cho nhóm trước khi kết nối.")
            secret.chmod(0o600)
            answer=fake.return_value.getresponse.return_value
            answer.status=500
            failed=False
            try:job.notice(empty,"monitor","STALE",secret)
            except ValueError: failed=True
            state=empty/".telegram-monitor.status"
            retained=not state.exists()
            answer.status=200
            answer.read.return_value=b'{"ok":true}'
            with open(os.devnull,"w") as sink, contextlib.redirect_stdout(sink):
                job.notice(empty,"monitor","STALE",secret)
                job.notice(empty,"monitor","STALE",secret)
            check(failed and retained and state.read_text().strip()=="STALE" and fake.call_count==2,
                  "API mô phỏng trả 500 rồi 200. Lượt lỗi không làm mất lần thử kế tiếp.")
        log=empty/"events.log"
        with log.open("a") as f:f.write("2026-12-12T00:00:00Z OK sample label=<kiểm-tra>\n")
        page=base/"replay.html"
        run("dashboard.py","--log",log,"--export",page)
        check("<kiểm-tra>" not in page.read_text() and r"\u003c" in page.read_text() and "DRY_RUN" in page.read_text(),
              "Xuất HTML ngoại tuyến và giữ ký tự đặc biệt dưới dạng dữ liệu.")
        with dashboard.service(log,0) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                index,body=probe("/")
                status,payload=probe("/data.json")
                check(server.server_address[0]=="127.0.0.1" and index==status==200 and "Giám sát sao lưu" in body.decode() and
                      json.loads(payload)==dashboard.rows(log) and probe("/other")[0]==404 and probe("/","POST")[0]==501,
                      "Bảng giám sát trên loopback hiển thị đúng nhật ký, từ chối ghi và đường dẫn ngoài danh sách.")
            finally:
                server.shutdown()
                thread.join()
    if counter!=34:sys.exit(1)
    print("RESULT 12/12 PASS (T23-T34)")
