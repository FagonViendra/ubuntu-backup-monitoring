#!/usr/bin/env python3
"""Measure complete CLI commands on synthetic inputs, CSV on stdout."""
import csv
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parent
N = 8 * 1024 * 1024
reps = 5
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["dataset", "trial", "files", "input_bytes", "archive_bytes",
              "backup_ms", "restore_ms", "diff_rc"])
env = os.environ.copy()
for key in ["KEEP", "RESERVE_MIB", "CPU_LIMIT", "RAM_LIMIT", "DISK_LIMIT", "MAX_AGE_H"]:
    env.pop(key, None)

def cli(*args):
    begin = time.perf_counter_ns()
    p = subprocess.run(["/usr/bin/bash", str(BASE/"lab.sh"), *args], env=env,
                       check=True, stdout=subprocess.PIPE, text=True)
    return (time.perf_counter_ns() - begin) / 1e6, p.stdout.strip()

def log_bytes():
    buf = bytearray()
    for i in range(200000):
        buf.extend(f"2026-12-01T08:{i//60%60:02d}:{i%60:02d}Z INFO request={i:08d} GET /item/{i%127} status=200\n".encode())
        if len(buf) >= N:
            return bytes(buf[:N])
    raise AssertionError("not enough input")

log = log_bytes()
random_blob = random.Random(316901).randbytes(N)
cases = [("log1", log, 1), ("log1024", log, 1024), ("random1", random_blob, 1)]
for rep in range(reps):
    # Đổi thứ tự mỗi vòng. Mỗi lượt dùng kho và thư mục đích mới.
    shift = rep % len(cases)
    for label, data, count in cases[shift:] + cases[:shift]:
        with tempfile.TemporaryDirectory(prefix="ulab-bench-", dir="/tmp") as d:
            root = Path(d) / "lab"
            env["LAB_HOME"] = str(root)
            cli("init")
            (root/"source").rename(root/"example")
            src = root/"source"
            src.mkdir(mode=0o700)
            piece = N // count
            for idx in range(count):
                (src/f"part-{idx:04d}").write_bytes(data[idx*piece:(idx+1)*piece])
            b, _ = cli("backup")
            _, name = cli("list")
            arch = (root/"repo"/name/"data.tar.gz").stat().st_size
            r, _ = cli("restore", name, "check")
            diff = subprocess.run(["diff", "-qr", str(src), str(root/"recovered/check")],
                                  stdout=subprocess.PIPE, check=True)
            out.writerow([label, rep+1, count, N, arch, f"{b:.2f}", f"{r:.2f}", diff.returncode])
            sys.stdout.flush()
