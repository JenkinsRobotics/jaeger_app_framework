"""JROS Demo — entry point.

    python main.py               the GUI (chat with Lilith-demo)
    python main.py --headless 5  core only, no Qt (CI / smoke)
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from app import JaegerApp  # noqa: E402
from core.messages import MESSAGES, ChatMessage  # noqa: E402

_HERE = pathlib.Path(__file__).parent


def main() -> int:
    parser = argparse.ArgumentParser(description="JROS Demo")
    parser.add_argument("--headless", type=float, default=0.0,
                        metavar="SECONDS")
    args = parser.parse_args()

    app = JaegerApp(_HERE, registry=MESSAGES)

    if args.headless:
        app.spec.event_loop = "none"
        app.boot()
        try:
            replies: list[str] = []
            app.bus.subscribe("/sense/chat",
                              lambda m: replies.append(m.text))
            for line in ("hi", "led red", "jog 40", "status"):
                app.bus.publish(ChatMessage(text=line))
                time.sleep(1.2)
            print("\n--- conversation ---")
            for r in replies:
                print(f"  lilith: {r}")
            print("\n--- node table ---")
            for row in app.supervisor.ls():
                print(f"  {row}")
            time.sleep(max(0.0, args.headless - 5.0))
        finally:
            app.shutdown()
        return 0

    return app.run()


if __name__ == "__main__":
    sys.exit(main())
