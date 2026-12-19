"""Pure, deterministic CPU, RAM and disk scenarios for the Ubuntu Lab dashboard."""
from datetime import datetime, timezone


SCENARIOS = ("disk", "cpu", "ram", "all")
LIMITS = {"cpu": 85, "ram": 85, "disk": 90}  # Default >= comparisons from lab.sh monitor
SAMPLES_PER_STEP = 15
_START = datetime(2000, 1, 1, 2, tzinfo=timezone.utc)  # 09:00 UTC+7 on the demo clock
_START_MS = int(_START.timestamp()) * 1000

# Each set of three targets covers 15 simulated seconds. The first value is
# the initial condition. Metrics outside the selected incident stay healthy.
_NORMAL = {
    "cpu": (18, 25, 16, 22,  19, 27, 20,  28, 18, 25,  14, 24, 21),
    "ram": (45, 46, 49, 48,  47, 50, 49,  52, 51, 48,  47, 49, 48),
    "disk": (69, 69, 70, 70,  70, 70, 71,  71, 71, 71,  71, 72, 72),
}
_INCIDENT = {
    "cpu": (18, 25, 16, 22,  48, 79, 88,  94, 97, 99,  65, 33, 21),
    "ram": (45, 46, 49, 48,  65, 79, 89,  93, 97, 98,  81, 60, 48),
    "disk": (69, 69, 70, 70,  77, 86, 92,  96, 99, 100,  91, 80, 72),
}


def _sample(targets, second):
    """Interpolate between five-second targets without sleeping or sampling the host."""
    i, offset = divmod(second, 5)
    return round(targets[i] + (targets[i + 1] - targets[i]) * (offset + 1) / 5)


def _alerts(readings):
    return [key.upper() for key, limit in LIMITS.items() if readings[key] >= limit]


def simulate(scenario, step):
    """Return a fresh dashboard view through the requested step, inclusive."""
    if scenario not in SCENARIOS:
        raise ValueError("scenario must be disk, cpu, ram or all")
    if type(step) is not int or not 1 <= step <= 4:
        raise ValueError("step must be an integer from 1 to 4")

    series = {
        key: (_INCIDENT if scenario in (key, "all") else _NORMAL)[key]
        for key in LIMITS
    }
    points, events = [], []
    for second in range(step * SAMPLES_PER_STEP):
        stamp = _START_MS + second * 1000
        readings = {key: _sample(values, second) for key, values in series.items()}
        # Null slots explicitly mean no HTTP, latency or archive observations.
        points.append([stamp, None, None, readings["cpu"], readings["ram"],
                       readings["disk"], None, None])
        if (second + 1) % SAMPLES_PER_STEP:
            continue

        alerts = _alerts(readings)
        fields = {"simulated": "1", "scenario": scenario, "step": str(len(events) + 1)}
        fields.update({key: f"{value}%" for key, value in readings.items()})
        # As in lab.sh, exceeding a resource limit is a monitor warning.
        # Keep alerts last because dashboard.rows reads it to the end of the line.
        if alerts:
            fields["alerts"] = " ".join(alerts)
        events.append({
            "time": datetime.fromtimestamp(stamp // 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "level": "WARN" if alerts else "OK",
            "task": "monitor",
            "fields": fields,
            "detail": " ".join(f"{key}={value}" for key, value in fields.items()),
        })

    return {
        "mode": "simulation", "simulated": True, "scenario": scenario, "step": step,
        "stamp": stamp, "points": points, "events": events, "archives": [],
        "limits": LIMITS.copy(), "alerts": alerts,
    }
