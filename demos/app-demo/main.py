"""App Demo — entry point.

    python main.py               the GUI (the thing to try out)
    python main.py --headless 5  boot core only, run 5 s, exit
                                 (CI / smoke; no Qt needed)

The whole app is jaeger.toml + config.yaml + nodes/ + surfaces/ on
top of the chassis copy in app/ — the format, demonstrated.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from app import JaegerApp  # noqa: E402
from core.messages import MESSAGES, MotorCommand  # noqa: E402

_HERE = pathlib.Path(__file__).parent


def main() -> int:
    parser = argparse.ArgumentParser(description="App Demo")
    parser.add_argument("--headless", type=float, default=0.0,
                        metavar="SECONDS",
                        help="boot the core without Qt, run N seconds")
    args = parser.parse_args()

    app = JaegerApp(_HERE, registry=MESSAGES)

    if args.headless:
        app.spec.event_loop = "none"   # core only — no surfaces
        app.boot()
        try:
            print("\n--- node table ---")
            for row in app.supervisor.ls():
                print(f"  {row}")
            app.bus.publish(MotorCommand(cmd="jog", speed=40))
            time.sleep(args.headless)
            print("\n--- after run ---")
            for row in app.supervisor.ls():
                print(f"  {row}")
            print(f"\n--- diagnose motor ---\n  "
                  f"{app.supervisor.diagnose('motor')}")
        finally:
            app.shutdown()
        return 0

    return app.run()


if __name__ == "__main__":
    sys.exit(main())
