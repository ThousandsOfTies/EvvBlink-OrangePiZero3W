"""Evv lifecycle hooks for EvvBlink-OrangePiZero3W (Linux gpio-sim / shared Web Bridge)."""
import json
import os
import signal
import subprocess
import sys
import time
from urllib.request import ProxyHandler, Request, build_opener

from build import ROOT, verify, wiring

PORT = int(os.getenv("EVV_PANEL_PORT", "8803"))
URL = f"http://127.0.0.1:{PORT}"
LOG = ROOT / ".evv" / ("sim.log" if PORT == 8803 else f"sim-{PORT}.log")
PID_FILE = ROOT / ".evv" / ("sim.pid" if PORT == 8803 else f"sim-{PORT}.pid")
PRODUCT_ID = "blink-orangepi-zero3w"
OPENER = build_opener(ProxyHandler({}))


def request(path, data=None):
    req = URL + path
    if data is not None:
        req = Request(req, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with OPENER.open(req, timeout=2) as response:
        return json.load(response)


def state():
    try:
        return request("/api/state")
    except OSError:
        return None


def read_pid():
    try:
        return int(PID_FILE.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


def edge_count(line, seconds):
    end = time.monotonic() + seconds
    prior = request("/api/state")["gpio"]["leds"][str(line)]
    edges = 0
    while time.monotonic() < end:
        current = request("/api/state")["gpio"]["leds"][str(line)]
        edges += int(current != prior)
        prior = current
        time.sleep(0.02)
    return edges


def test():
    _, _, _, lines = wiring()
    gpio = request("/api/state")["hardware"]["gpio"]
    if [entry["line"] for entry in gpio["buttons"]] != [lines["button"]]:
        raise ValueError("The running panel does not match this Product")
    button, led = lines["button"], lines["led"]

    def set_button(value):
        request("/api/button", {"line": button, "value": value})

    set_button(False)
    try:
        idle_edges = edge_count(led, 1.15)
        set_button(True)
        first_press = edge_count(led, 0.75)
        held = edge_count(led, 0.75)
        set_button(False)
        time.sleep(0.08)
        set_button(True)
        time.sleep(0.08)
        set_button(False)
        second_press = edge_count(led, 1.15)
    finally:
        set_button(False)
    if not (1 <= idle_edges <= 3 and first_press >= 4 and held >= 4 and 1 <= second_press <= 3):
        raise ValueError(f"Unexpected LED edges: {idle_edges}, {first_press}, {held}, {second_press}")
    print(f"PASS: GPIO/WebPanel edges {idle_edges}, {first_press}, {held}, {second_press}; hold counted once")
    print(verify())


def run():
    raise SystemExit(subprocess.call([sys.executable, "-u", "-B", "simulation/server.py"], cwd=ROOT))


def start():
    if state() is not None:
        print(URL)
        return
    if sys.platform != "linux":
        raise SystemExit("Local gpio-sim simulation requires Linux or WSL root.")
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("wb") as log:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-B", "simulation/server.py"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    PID_FILE.write_text(f"{proc.pid}\n", encoding="ascii")
    for _ in range(120):
        if state() is not None:
            print(URL)
            return
        if proc.poll() is not None:
            break
        time.sleep(0.2)
    raise SystemExit(f"Simulator failed to start. See {LOG}")


def status():
    current = state()
    print(json.dumps({
        "product": PRODUCT_ID,
        "url": URL,
        "ready": current is not None,
        "pid": read_pid(),
        "state": current,
    }, ensure_ascii=False))


def logs():
    if not LOG.is_file():
        print("No simulator logs found.")
        return
    print(LOG.read_text(encoding="utf-8", errors="replace")[-3500:])


def stop():
    pid = read_pid()
    if pid is not None and os.name != "nt":
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        for _ in range(80):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
        else:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    PID_FILE.unlink(missing_ok=True)
    print("Stopped")


if __name__ == "__main__":
    try:
        cmd = sys.argv[1] if len(sys.argv) > 1 else "start"
        actions = {"start": start, "run": run, "status": status, "test": test, "logs": logs, "stop": stop}
        if cmd not in actions:
            raise ValueError("Expected start | run | status | test | stop | logs")
        actions[cmd]()
    except KeyboardInterrupt:
        pass
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        raise SystemExit(f"Blink simulation: {error}")
