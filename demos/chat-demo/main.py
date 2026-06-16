"""chat-demo entry point."""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from app import JaegerApp  # noqa: E402
from core.messages import ChatMessage, MESSAGES  # noqa: E402

_HERE = pathlib.Path(__file__).parent


def main() -> int:
    parser = argparse.ArgumentParser(description="chat-demo")
    parser.add_argument("--headless", type=float, default=0.0,
                        metavar="SECONDS",
                        help="boot core only, run N seconds, exit")
    args = parser.parse_args()

    app = JaegerApp(_HERE, registry=MESSAGES)
    if args.headless:
        app.spec.event_loop = "none"
        app.boot()
        try:
            replies = []
            app.bus.subscribe("/sense/chat_reply", replies.append)
            app.bus.publish(ChatMessage(text="hi", source="headless"))
            time.sleep(args.headless)
            for reply in replies:
                print(reply.text)
        finally:
            app.shutdown()
        return 0
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
