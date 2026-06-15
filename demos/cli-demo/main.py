"""cli-demo — Pattern 0 reference implementation.

    python main.py                run the interactive REPL
    python main.py --headless 3   boot core only, run 3 s, exit
                                  (CI / smoke; no input needed)

The whole app is jaeger.toml + main.py + the chassis copy in app/.
~80 lines of glue. The structural guarantees (slot, atexit, signals)
come from the chassis; the REPL is just print() + input().

This is the shape you want for any CLI tool: Hermes-flavored, ollama-
CLI-flavored, Claude-Code-flavored. Close the terminal → app dies.
A second `python main.py` refuses with the running PID.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from app import JaegerApp  # noqa: E402
from app.app import SecondInstanceError  # noqa: E402

_HERE = pathlib.Path(__file__).parent


def _repl(app: JaegerApp) -> int:
    """Tiny interactive REPL. Demonstrates that the chassis is alive
    behind a regular print/input loop. Type 'help', 'status', 'echo
    <text>', or 'quit'."""
    print()
    print("  cli-demo ready. Type 'help' for commands, 'quit' to exit.")
    print(f"  (slot held: {app._slot_file.relative_to(_HERE)})")
    print()
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        cmd, _, arg = line.partition(" ")
        cmd = cmd.lower()
        if cmd in ("quit", "exit", "q"):
            return 0
        if cmd == "help":
            print("  commands: help, status, echo <text>, ping, quit")
            continue
        if cmd == "status":
            print(f"  app:       {app.spec.name} v{app.spec.version}")
            print(f"  mode:      {app.spec.mode}")
            print(f"  bus:       {app.spec.bus.backend}")
            print(f"  pid:       {app._slot_file.read_text().strip()}")
            continue
        if cmd == "echo":
            print(f"  {arg}")
            continue
        if cmd == "ping":
            print("  pong")
            continue
        print(f"  unknown command: {cmd!r}. try 'help'.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", type=float, default=0.0,
                        metavar="SECONDS",
                        help="boot + sleep N seconds + exit "
                             "(CI / smoke)")
    args = parser.parse_args()

    # Boot the chassis — slot acquisition refuses a second launch
    # loudly. event_loop = "none" in the manifest means boot()
    # returns control after setting up slot + signals + atexit.
    try:
        app = JaegerApp(_HERE).boot()
    except SecondInstanceError as exc:
        print(f"cli-demo: {exc}", file=sys.stderr)
        return 1

    try:
        if args.headless:
            print(f"  cli-demo running headless for {args.headless}s...")
            time.sleep(args.headless)
            print("  done.")
            return 0
        return _repl(app)
    finally:
        # atexit-registered shutdown will run on process exit too,
        # but calling it explicitly here makes the lifecycle visible
        # in --headless mode.
        app.shutdown()


if __name__ == "__main__":
    sys.exit(main())
