"""Exercise the complete, isolated web demo and its optional four-step mode."""
import http.client
import os
from pathlib import Path
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from dashboard import rows
from observer import presentation_step

ROOT = Path(__file__).resolve().parent
NGINX = os.environ.get("NGINX_BIN") or shutil.which("nginx") or "/usr/sbin/nginx"


def read_prompt(process, final):
    data = bytearray()
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if select.select([process.stdout], [], [], .1)[0]:
            part = os.read(process.stdout.fileno(), 16384)
            if not part:
                break
            data.extend(part)
        if "Nhấn Enter".encode() in data and data.endswith(b" "):
            if not select.select([process.stdout], [], [], .05)[0]:
                text = data.decode("utf8")
                if ("để kết thúc" in text) == final:
                    return text
    raise AssertionError(data.decode("utf8", errors="replace"))


@unittest.skipUnless(sys.platform.startswith("linux") and os.access(NGINX, os.X_OK),
                     "Set NGINX_BIN to the lab's Nginx executable on Linux")
class WebDemoTest(unittest.TestCase):
    def exercise(self, total):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            # A private copy prevents a running dashboard from following the test.
            for pattern in ("*.py", "*.sh", "index.html"):
                for item in ROOT.glob(pattern):
                    shutil.copyfile(item, folder / item.name)
            log = folder / "web.log"
            args = ["bash", "web-demo.sh", "--step"]
            if total == 4:
                args.append("--web-only")
            args.extend(["--record", str(log)])
            env = dict(os.environ, NGINX_BIN=str(Path(NGINX).resolve()), NO_COLOR="1",
                       PYTHONDONTWRITEBYTECODE="1")
            with subprocess.Popen(args, cwd=folder, env=env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
                try:
                    for n in range(1, total + 1):
                        block = read_prompt(proc, n == total)
                        self.assertEqual(block.count("BƯỚC "), 1, block)
                        self.assertIn(f"BƯỚC {n}/{total}", block)
                        self.assertIn("NGINX THẬT" if n <= 4 else "MÔ PHỎNG", block)
                        if n < total:
                            self.assertIn(f"Nhấn Enter → {n+1}/{total}", block)
                        if n == 1:
                            port = int(re.search(r"127\.0\.0\.1:(\d+)/index\.html", block)[1])
                            children = Path(f"/proc/{proc.pid}/task/{proc.pid}/children").read_text().split()
                            self.assertEqual(len(children), 1)
                            cmd = Path(f"/proc/{children[0]}/cmdline").read_bytes()
                            sandbox = Path(os.fsdecode(re.search(rb"/tmp/ulab-web\.[A-Za-z0-9]{8}", cmd)[0]))
                        with self.subTest(stage=n):
                            state = presentation_step(sandbox)
                            self.assertEqual((state["number"], state["total"]), (n, total))
                            self.assertIn(state["title"], block)
                            self.assertEqual("simulation" in state, n > 4)
                            if n > 4:
                                snapshot = state["simulation"]
                                self.assertIs(snapshot["simulated"], True)
                                self.assertEqual(snapshot["alerts"], {5: ["DISK"], 6: ["RAM"], 7: []}[n])
                                self.assertEqual(snapshot["blocked"], n == 5)
                                self.assertEqual("low_space" in block, n == 5)
                                self.assertIn(snapshot["message"], block)
                            con = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
                            try:
                                con.request("GET", "/index.html")
                                res = con.getresponse()
                                self.assertEqual(res.status, 404 if n in (2, 3) else 200)
                                if res.status == 200:
                                    self.assertEqual(res.read(), (folder / "index.html").read_bytes())
                            finally:
                                con.close()
                            if n >= 4:
                                self.assertEqual(log.read_bytes(), (sandbox / "lab/events.log").read_bytes())
                        proc.stdin.write(b"\n")
                        proc.stdin.flush()
                    self.assertEqual(proc.wait(timeout=5), 0)
                    self.assertFalse(sandbox.exists())
                    events = rows(log)
                    self.assertEqual([e["fields"]["code"] for e in events if e["task"] == "http"],
                                     ["200", "404", "200"])
                    self.assertTrue(any(e["fields"].get("rc") == "3" for e in events))
                    self.assertFalse(any("simulated" in e["fields"] for e in events))
                finally:
                    if proc.poll() is None:
                        proc.communicate(input=b"\n"*8, timeout=15)

    def test_integrated(self):
        self.exercise(7)

    def test_web_only(self):
        self.exercise(4)


if __name__ == "__main__":
    unittest.main()
