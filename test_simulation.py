"""Regression checks for synthetic resource scenarios. Run with python3 -B -m unittest test_simulation."""
import json
import io
import re
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from simulation import LIMITS, SCENARIOS, SAMPLES_PER_STEP, _alerts, simulate
from simulate import checkpoint, presentation, terminal, STAGES


class SimulationTests(unittest.TestCase):
    def test_inclusive_thresholds(self):
        self.assertEqual(LIMITS, {"cpu": 85, "ram": 85, "disk": 90})
        below = {key: limit - 1 for key, limit in LIMITS.items()}
        self.assertEqual(_alerts(below), [])
        for key, limit in LIMITS.items():
            for value in (limit, limit + 1):
                self.assertEqual(_alerts({**below, key: value}), [key.upper()])
        self.assertEqual(_alerts(LIMITS), ["CPU", "RAM", "DISK"])

    def test_four_phases_and_isolation(self):
        peaks = {"cpu": 99, "ram": 98, "disk": 100}
        self.assertEqual(set(SCENARIOS), {*peaks, "all"})
        for scenario in SCENARIOS:
            affected = list(peaks) if scenario == "all" else [scenario]
            for step, level in enumerate(("OK", "WARN", "WARN", "OK"), 1):
                with self.subTest(scenario=scenario, step=step):
                    view = simulate(scenario, step)
                    self.assertEqual((view["scenario"], view["step"]), (scenario, step))
                    event = view["events"][-1]
                    self.assertEqual(event["level"], level)
                    alerts = [key.upper() for key in affected] if level == "WARN" else []
                    self.assertEqual(view["alerts"], alerts)
                    self.assertEqual(event["fields"].get("alerts", "").split(), alerts)
                    for i, key in enumerate(peaks, start=3):
                        values = [point[i] for point in view["points"]]
                        self.assertTrue(all(0 <= x <= 100 for x in values))
                        self.assertEqual(event["fields"][key], f"{values[-1]}%")
                        if key not in affected:
                            self.assertLess(max(values), LIMITS[key])
                        elif step == 3:
                            self.assertEqual(values[-1], peaks[key])
                        self.assertEqual(values[-1] >= LIMITS[key], key.upper() in alerts)

    def test_simulated_clock_and_history(self):
        self.assertEqual(SAMPLES_PER_STEP, 15)
        for scenario in SCENARIOS:
            full = simulate(scenario, 4)
            self.assertEqual(full["points"][0][0], 946692000000)
            for step in range(1, 5):
                view = simulate(scenario, step)
                self.assertEqual(view["events"], full["events"][:step])
                self.assertEqual(view["points"], full["points"][:step * SAMPLES_PER_STEP])
                self.assertEqual(len(view["points"]), step * SAMPLES_PER_STEP)
                self.assertEqual(view["stamp"], view["points"][-1][0])
                event_time = datetime.fromisoformat(view["events"][-1]["time"].replace("Z", "+00:00"))
                self.assertEqual(int(event_time.timestamp()) * 1000, view["stamp"])
            times = [p[0] for p in full["points"]]
            self.assertTrue(all(b - a == 1000 for a, b in zip(times, times[1:])))

    def test_identified_as_synthetic_without_web_or_archive_results(self):
        for name in SCENARIOS:
            view = simulate(name, 4)
            self.assertEqual(json.loads(json.dumps(view)), view)
            self.assertEqual(view["mode"], "simulation")
            self.assertIs(view["simulated"], True)
            self.assertEqual(view["archives"], [])
            for point in view["points"]:
                self.assertEqual(len(point), 8)
                self.assertEqual(point[1:3] + point[6:], [None] * 4)
            for event in view["events"]:
                self.assertEqual(event["task"], "monitor")
                self.assertEqual(event["fields"]["simulated"], "1")
                self.assertIn("simulated=1", event["detail"])

    def test_no_io_and_independent_results(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("unexpected I/O or sleep")

        with (patch("builtins.open", forbidden), patch("io.open", forbidden),
              patch("time.sleep", forbidden), patch("socket.socket", forbidden),
              patch("subprocess.Popen", forbidden), patch("os.system", forbidden)):
            initial = simulate("all", 3)
            expected = simulate("all", 3)
            initial["events"].clear()
            initial["points"][0][3] = -1
            initial["limits"].clear()
            self.assertEqual(simulate("all", 3), expected)
            self.assertEqual(expected["limits"]["disk"], 90)

    def test_invalid_arguments(self):
        for name in ("", "nginx", "DISK", None):
            with self.assertRaises(ValueError):
                simulate(name, 1)
        for step in (-1, 0, 5, 1.0, True, None, "2", 10**9):
            with self.assertRaises(ValueError):
                simulate("all", step)

    def test_space_check_and_recovery(self):
        for name in SCENARIOS:
            states = [checkpoint(simulate(name, n)) for n in range(1, 5)]
            self.assertEqual([s["monitor"] for s in states], [0, 2, 2, 0])
            self.assertEqual([s["blocked"] for s in states], [False, False, name in ("all", "disk"), False])
            self.assertGreater(states[1]["free"], 24)
            if name in ("all", "disk"):
                self.assertEqual(states[2]["free"], 0)
            self.assertGreater(states[3]["free"], 24)

    def test_terminal_waits_for_enter_and_does_not_touch_live_data(self):
        output = io.StringIO()
        prompts = []

        def enter(prompt):
            prompts.append(prompt)
            self.assertIn(f"[{len(prompts)}/4]", prompt)
            self.assertNotIn(f"{len(prompts)}. {STAGES[len(prompts)-1]}", output.getvalue())
            return ""

        with (redirect_stdout(output), patch("builtins.input", enter),
              patch("io.open", side_effect=AssertionError),
              patch("builtins.open", side_effect=AssertionError),
              patch("socket.socket", side_effect=AssertionError),
              patch("subprocess.Popen", side_effect=AssertionError)):
            terminal("disk")
        self.assertEqual(len(prompts), 4)
        self.assertEqual(output.getvalue().count("low_space"), 1)
        self.assertIn("4. Phục hồi", output.getvalue())

    def test_offline_page_matches_source_and_has_no_network(self):
        html = presentation()
        target = Path(__file__).resolve().parent / "mo-phong" / "Tai-nguyen.html"
        self.assertEqual(html.encode("utf-8"), target.read_bytes())
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("fetch(", html)
        self.assertNotIn("/status.json", html)
        self.assertIn("Dữ liệu mô phỏng", html)
        raw = re.search(r'<script id="simulation-data" type="application/json">(.*?)</script>', html)
        data = json.loads(raw.group(1))
        self.assertIs(data["simulated"], True)
        self.assertEqual(set(data["scenarios"]), set(SCENARIOS))
        for name, deck in data["scenarios"].items():
            self.assertEqual(len(deck["points"]), 60)
            for i, state in enumerate(deck["steps"], 1):
                self.assertEqual(state, checkpoint(simulate(name, i)))

    def test_thresholds_match_lab_defaults(self):
        lab = (Path(__file__).resolve().parent / "lab.sh").read_text(encoding="utf-8")
        for name, value in LIMITS.items():
            self.assertIn(name.upper() + "_LIMIT:-" + str(value) + "}", lab)
        self.assertIn("RESERVE_MIB:-16}", lab)


if __name__ == "__main__":
    unittest.main()
