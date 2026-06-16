# app-demo — Pattern 1 + Tray reference

The Jaeger app format Pattern 1 + Tray standard, runnable.
Single-Dock-icon PySide6 app, menu bar persists when you close the
main window, tray icon in the system menu bar as the always-on
indicator. Same shape as Affinity, Spotify, Slack, ChatGPT desktop.

**Use this as the template for any new GUI app.**

Inside: three nodes (two threads, one **subprocess**) on a ZMQ bus,
supervised with systemd-style restart policy — built entirely from
`jaeger.toml` + `config.yaml` + `nodes/` + `surfaces/` on the chassis
copy in `app/`.

## GUI/core boundary

The PySide files in `surfaces/` are shell code: widgets, event wiring,
dialogs, and rendering only. Toolkit-neutral behavior lives in `core/`:
`core/messages.py` defines the bus contract, and `core/demo_logic.py`
builds LED/motor commands plus plain string/table formatting. If this
demo were rebuilt in Swift, `surfaces/` would change; `core/`, `nodes/`,
`jaeger.toml`, and the chassis contract should not.

## The pattern, walked

1. Launch — main window opens AND tray icon appears in the menu bar
2. Close the main window — window goes away, **tray icon stays**
3. Click tray → "Show / raise window" — main window reopens, same
   process, same supervisor table, same bus state
4. Tray → "Quit" (or Cmd+Q) — everything dies together: windows,
   motor subprocess, broker, slot file released

The flag that makes this work: `shell_quits_core = false` in
`jaeger.toml`. The chassis wires it to `QApplication.setQuitOnLastWindowClosed(False)`.

## Run it

(First time? Install from the repo root: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"` — see ../../README.md.)

```bash
cd demos/app-demo
../../.venv/bin/python main.py
```

(Headless smoke, no GUI: `../../.venv/bin/python main.py --headless 5`)

## What to try (the demo script)

1. **Watch it boot** — the Nodes table shows `pulse` and `ledsim`
   (thread backend) and `motor` (subprocess — check Activity Monitor:
   it is a real separate Python process). The pulse bar sweeps
   immediately; motor heartbeat age stays under ~1 s.
2. **💥 Crash the motor** — the red button hard-kills the subprocess
   (`os._exit(1)`, standing in for any real fault). Watch the log:
   the supervisor notices, backs off, restarts it. The table's
   `restarts` column ticks up; the motor PID in the telemetry panel
   CHANGES — it's genuinely a new process. Everything else never
   blinked. Crash it five times fast and the burst limit gives up
   (Diagnose says `crash_loop: true`) — restart it manually with the
   Restart button.
3. **Stop / Start / Restart / Diagnose** — select a node row, use the
   verbs. Stop `ledsim`, send LED commands (nothing happens — it's
   off), start it again. Diagnose shows one screen: state, backend,
   uptime, restart history, last error, live health details.
4. **Drive the "robot"** — LED color buttons (ledsim renders them);
   motor jog slider + Jog (runs, then auto-neutralizes after 2 s —
   the firmware-clamp habit); STOP is immediate.
5. **Windows are free** — "New Monitor Window" as many times as you
   like; close them individually. One Dock icon the whole time.
6. **Everything dies together** — quit from the tray icon (or close
   the main window). Then check: `ps aux | grep motor_sim` — nothing.
   The `.run/` registry is empty. No orphans, ever — even after a
   force-kill, the next boot reaps leftovers before starting.
7. **Single instance** — with the demo running, start a second one in
   another terminal: it refuses, naming the running PID.

## Not in the demo (format features, reserved)

Split mode (core outliving the shell), autostart (LaunchAgent),
global-hotkey popup, `.app` bundle — see the spec + plan.
