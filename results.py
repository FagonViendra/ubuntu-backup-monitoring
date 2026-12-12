#!/usr/bin/env python3
"""Tính lại các số liệu thuyết trình từ CSV và nhật ký gốc. Python 3.12, chỉ đọc."""
import argparse
import csv
import re
import statistics as st
from collections import defaultdict
from pathlib import Path

def check(condition, reason):
    if not condition:
        raise ValueError(reason)

def vi(x, places=2):
    return f"{x:.{places}f}".replace(".", ",")

def bench(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as fp:
        for r in csv.DictReader(fp):
            check(int(r["diff_rc"]) == 0, "Có lượt không khớp cây tham chiếu")
            check(int(r["input_bytes"]) == 8 * 1024**2, "Khác kích thước đầu vào 8 MiB")
            groups[r["dataset"]].append(r)
    names = {"log1":"Một tệp nhật ký", "log1024":"1.024 tệp nhật ký", "random1":"Một tệp giả ngẫu nhiên"}
    check(set(groups) == set(names), "Cần đủ ba bộ dữ liệu")
    print("Trung vị của 5 lượt mỗi bộ, mỗi lượt xử lý 8 MiB")
    print("Dữ liệu                  Gói/nguồn    Sao lưu (ms)    Phục hồi (ms)")
    for key, label in names.items():
        rows = groups[key]
        check(sorted(int(r["trial"]) for r in rows) == [1,2,3,4,5], "Thiếu hoặc trùng lượt "+key)
        ratio = st.median(100 * int(r["archive_bytes"]) / int(r["input_bytes"]) for r in rows)
        save = st.median(float(r["backup_ms"]) for r in rows)
        restore = st.median(float(r["restore_ms"]) for r in rows)
        print(f"{label:24} {vi(ratio)+'%':>9} {vi(save):>15} {vi(restore):>16}")
    print("Đối chiếu cây tệp bằng diff đạt 15/15 lượt.")

def web(path):
    data = path.read_text(encoding="utf-8")
    trials = re.split(r"^Trial \d+\s*$", data, flags=re.MULTILINE)[1:]
    check(len(trials)==5, "Cần năm lượt tự động có tiêu đề Trial")
    values = []
    for i, trial in enumerate(trials,1):
        hashes = re.findall(r"HTTP 200  SHA-256 ([0-9a-f]{64})", trial)
        check(len(hashes)==2 and hashes[0]==hashes[1], f"Mã băm trang khác nhau ở lượt {i}")
        check("HTTP 404" in trial and "restore_B=3" in trial and "PASS Nginx 200/404/200  cmp=0" in trial,
              f"Thiếu xác nhận phục hồi trang ở lượt {i}")
        elapsed = re.findall(r"^elapsed_ms=(\d+)$", trial, flags=re.MULTILINE)
        check(len(elapsed)==1, f"Thiếu hoặc thừa số đo ở lượt {i}")
        values.append(int(elapsed[0]))
    print("\nNginx khôi phục đúng nội dung trong 5/5 lượt.")
    print("Thời gian từng lượt (ms)", ", ".join(map(str,values)))
    print("Trung vị", vi(st.median(values)/1000,3), "giây từ HTTP 404 đến khi xác minh HTTP 200 và nội dung.")
    print("Khoảng quan sát", min(values), "đến", max(values), "ms.")

if __name__ == "__main__":
    ev = Path(__file__).resolve().parent / "evidence"
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, default=ev/"benchmark.csv")
    ap.add_argument("--web", type=Path, default=ev/"web.txt")
    args = ap.parse_args()
    try:
        bench(args.csv)
        web(args.web)
    except (OSError, KeyError, ValueError) as exc:
        ap.error(str(exc))
