"""Local Linux gpio-sim WebPanel server for EvvBlink-OrangePiZero3W."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from build import OUTPUT, verify, wiring
from embedded_workbench.linux_sim import local_devices

PORT = int(os.getenv("EVV_PANEL_PORT", "8803"))


def run():
    if sys.platform != "linux":
        raise SystemExit("Local gpio-sim simulation requires Linux or WSL root.")
    manifest, _, _, _ = wiring()
    runtime = ROOT / manifest["components"]["tools"] / "targets/linux-device/runtime"
    print(verify(), flush=True)
    with local_devices(runtime=runtime, hardware=OUTPUT, binaries=OUTPUT, port=PORT) as sim:
        sim.start_bridge(ROOT / "panel")
        sim.launch([str(OUTPUT / "blink"), "--gpiochip", str(sim.chip)])
        sim.wait()


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        pass
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        raise SystemExit(f"Blink simulation: {error}")
