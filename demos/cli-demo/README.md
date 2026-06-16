# cli-demo — Pattern 0 reference

The minimal Jaeger app format example for a **CLI tool**. About 80 lines
of glue on top of the chassis.

## Shell/core boundary

Pattern 0 has no GUI, but the same rule applies. `main.py` is the shell:
argument parsing, boot, REPL loop, and shutdown. Reusable behavior belongs
in `core/`, `nodes/`, or the chassis. That keeps a future TUI, GUI, daemon,
or script wrapper from inheriting terminal-specific logic.

## What it demonstrates

The Jenkins Robotics App Standard's Pattern 0:

- **Pure CLI.** Runs in a terminal. Close terminal = quit.
- **Single instance enforced by the chassis.** A second `python main.py`
  refuses with the running PID named.
- **Atexit teardown is structural.** No matter how the REPL exits, the
  chassis releases the slot.
- **Signal handling routes through chassis shutdown.** Ctrl-C is
  graceful, not corrupting.
- **One log line confirms it's a chassis-managed process.**

Same shape as Hermes, `ollama` CLI, Claude Code, VoiceLLM,
python_jaeger. Use this as the template for any new CLI tool.

## Run it

```bash
# Setup (once)
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"     # from the framework root

# REPL
.venv/bin/python main.py

# Headless smoke
.venv/bin/python main.py --headless 3

# Conformance tests
.venv/bin/python -m pytest tests/ -q
```

## The whole thing

```
cli-demo/
├── jaeger.toml      ← Pattern 0 manifest (event_loop=none, ui=tui)
├── main.py          ← ~80 lines: argparse + JaegerApp.boot() + REPL
├── app/             ← chassis copy (the format)
└── tests/           ← conformance suite (25 tests)
```

## What the manifest looks like

```toml
[app]
name = "cli-demo"
mode = "fused"
event_loop = "none"           # caller drives — the REPL is the loop
ui = "tui"
single_instance = true
shell_quits_core = true       # close terminal = quit
config = ""                   # no chassis-loaded config
```

## When to use this pattern

- Your tool runs inline with the user's existing terminal workflow
- The user doesn't expect a Dock icon or menu bar
- The work fits in one focused session (open terminal, do thing, close)
- Examples: build tools, deploy CLIs, AI assistants run via terminal,
  developer utilities, diagnostic tools

If your app needs a window or a tray icon, use the **`app-demo`**
(Pattern 1 + Tray) reference instead.
