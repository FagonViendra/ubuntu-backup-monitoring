#!/usr/bin/env python3
"""Trình diễn ngưỡng tài nguyên với số liệu mô phỏng trong Terminal hoặc HTML."""
import argparse
import base64
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from simulation import LIMITS, SCENARIOS, SAMPLES_PER_STEP, simulate

ROOT = Path(__file__).resolve().parent
SCENARIO_NAMES = {
    "all": "Tổng hợp", "disk": "Đầy ổ đĩa", "cpu": "CPU cao", "ram": "RAM cao",
}
STAGES = ("Bình thường", "Cảnh báo", "Nguy cấp", "Phục hồi")
# A fictitious 1 GiB volume, 8 MiB of input and lab.sh's default reserve.
CAPACITY, SOURCE, RESERVE = 1024, 8, 16


def checkpoint(view):
    """Apply the lab's space check to the fictitious volume. Never run backup."""
    _, _, _, cpu, ram, disk, _, _ = view["points"][-1]
    free = (100 - disk) * CAPACITY / 100
    return {
        "step": view["step"], "metrics": [cpu, ram, disk], "alerts": view["alerts"],
        "monitor": 2 if view["alerts"] else 0, "free": round(free, 1),
        "blocked": free < SOURCE + RESERVE,
    }


def web_snapshot(number):
    """Summarize one independent resource incident for the integrated web demo."""
    scenario, phase = {5: ("disk", 3), 6: ("ram", 3), 7: ("all", 4)}[number]
    state = checkpoint(simulate(scenario, phase))
    if state["blocked"]:
        message = (f"Ổ đĩa đã đầy. Cần {SOURCE + RESERVE} MiB cho dữ liệu và dự phòng. "
                   "Chặn trước khi nén, giữ các bản sao cũ.")
    elif state["alerts"]:
        message = ("Ổ đĩa đã đủ chỗ. RAM vượt ngưỡng nên giám sát cảnh báo. "
                   "Cảnh báo RAM không tự chặn sao lưu.")
    else:
        message = "Mọi chỉ số đã dưới ngưỡng. Dung lượng trống đủ để thử sao lưu lại."
    state.pop("step")
    return dict(state, simulated=True, message=message, limits=list(LIMITS.values()))


def print_snapshot(number):
    state = web_snapshot(number)
    cpu, ram, disk = state["metrics"]
    print(f"Số liệu giả lập  CPU {cpu}%   RAM {ram}%   Ổ đĩa {disk}%")
    print(f"Ngưỡng mặc định  CPU {LIMITS['cpu']}%   RAM {LIMITS['ram']}%   Ổ đĩa {LIMITS['disk']}%")
    print(f"Dung lượng trống giả lập {state['free']:.1f} MiB")
    if state["monitor"]:
        print("WARN monitor rc=2 alerts=" + " ".join(state["alerts"]))
    else:
        print("OK monitor rc=0")
    if state["blocked"]:
        print("ERROR backup low_space rc=1")
    print(state["message"])


def scenario_data(scenario):
    views = [simulate(scenario, i) for i in range(1, 5)]
    return {
        "name": SCENARIO_NAMES[scenario],
        "points": [p[3:6] for p in views[-1]["points"]],
        "steps": [checkpoint(v) for v in views],
    }


def presentation(initial="all"):
    if initial not in SCENARIOS:
        raise ValueError("unknown scenario")
    data = {
        "initial": initial, "simulated": True, "stages": STAGES,
        "limits": list(LIMITS.values()), "seconds": SAMPLES_PER_STEP,
        "capacity": CAPACITY, "source": SOURCE, "reserve": RESERVE,
        "scenarios": {key: scenario_data(key) for key in SCENARIO_NAMES},
    }
    source = ROOT / "ui"

    def read(name):
        return (source / name).read_text(encoding="utf-8")

    logo = read("ubuntu.svg").strip()
    html = read("simulation/template.html")
    for key, text in {
        "LOGO": logo, "FAV": base64.b64encode(logo.encode()).decode(),
        "FONT": read("dashboard/fonts.css"), "CSS": read("simulation/style.css"),
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c"),
        "SCRIPT": read("simulation/view.js"),
    }.items():
        html = html.replace(f"@@{key}@@", text)
    if "@@" in html:
        raise ValueError("Incomplete simulation template")
    return html


def terminal(scenario, auto=False):
    print(f"MÔ PHỎNG · {SCENARIO_NAMES[scenario]} · Số liệu giả lập, tách khỏi máy thật.")
    print(f"Ngưỡng cảnh báo   CPU ≥ {LIMITS['cpu']}%   RAM ≥ {LIMITS['ram']}%   Ổ đĩa ≥ {LIMITS['disk']}%")
    print(f"Ổ giả lập {CAPACITY} MiB · Nguồn {SOURCE} MiB + dự phòng {RESERVE} MiB.")
    for i, label in enumerate(STAGES, 1):
        if not auto:
            try:
                input(f"\n[{i}/4] Nhấn Enter để tiếp tục… ")
            except (EOFError, KeyboardInterrupt):
                print("\nĐã dừng mô phỏng.")
                return
        state = checkpoint(simulate(scenario, i))
        cpu, ram, disk = state["metrics"]
        print(f"\n{i}. {label} · MÔ PHỎNG")
        print(f"CPU {cpu}%   RAM {ram}%   Ổ đĩa {disk}%   Còn {state['free']:.1f} MiB")
        if state["alerts"]:
            print("WARN monitor rc=2 alerts=" + " ".join(state["alerts"]))
        else:
            print("OK monitor rc=0")
        if state["blocked"]:
            print("ERROR backup low_space rc=1 · Chặn trước khi nén.")
        else:
            print(f"Đủ chỗ theo điều kiện dung lượng (cần {SOURCE + RESERVE} MiB).")
    print("\nKết thúc mô phỏng · Không chạy sao lưu hay gửi thông báo.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", default="all", choices=SCENARIOS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--auto", action="store_true", help="In liền cả bốn bước")
    mode.add_argument("--export", type=Path, metavar="NEW.html", help="Xuất trang HTML ngoại tuyến mới")
    mode.add_argument("--web-step", type=int, choices=(5, 6, 7), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.web_step is not None:
        print_snapshot(args.web_step)
    elif args.export is None:
        terminal(args.scenario, args.auto)
    else:
        body = presentation(args.scenario).encode("utf-8")
        try:
            with args.export.open("xb") as f:
                f.write(body)
        except OSError as exc:
            parser.error(str(exc))
        print(f"OK {args.export}")


if __name__ == "__main__":
    main()
