"""Mochi Demo — entry point.

    python main.py               the companion GUI
    python main.py --headless 5  core only, no Qt (CI / smoke)
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from app import JaegerApp  # noqa: E402
from core.messages import MESSAGES, ModeCommand, ScriptCommand  # noqa: E402

_HERE = pathlib.Path(__file__).parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Mochi Demo")
    parser.add_argument("--headless", type=float, default=0.0,
                        metavar="SECONDS")
    args = parser.parse_args()

    app = JaegerApp(_HERE, registry=MESSAGES)

    if args.headless:
        app.spec.event_loop = "none"
        app.boot()
        try:
            frames: list = []
            app.bus.subscribe("/sense/frame", frames.append)
            time.sleep(2.0)
            app.bus.publish(ModeCommand(mode="scanner"))
            time.sleep(1.0)
            app.bus.publish(ScriptCommand(action="run", name="demo"))
            time.sleep(max(0.0, args.headless - 3.0))
            print(f"\n--- {len(frames)} frames received ---")
            if frames:
                last = frames[-1]
                print(f"  last: seq={last.seq} mode={last.mode} "
                      f"{last.width}x{last.height}")
            print("\n--- node table ---")
            for row in app.supervisor.ls():
                print(f"  {row}")
        finally:
            app.shutdown()
        return 0

    return app.run()


if __name__ == "__main__":
    sys.exit(main())
