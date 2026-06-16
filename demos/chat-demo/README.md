# chat-demo — Agentic chat app reference

A small companion chat app in the Jaeger app format. It keeps the
original Mochi feel of a simple companion window, but uses the JROS
agent baseline from day one: agent loop, tools, safety checks, memory,
prompt/persona assembly, and model adapters.

## GUI/core boundary

`surfaces/` is only the PySide shell: chat widgets, node table, and log
rendering. The durable app behavior lives outside the GUI:

- `agent/loop/` receives chat and runs the turn pipeline
- `agent/adapters/` selects the model backend
- `agent/tools/` exposes agentic actions
- `agent/prompts/` and `agent/personas/` own response context
- `core/safety.py` gates risky commands before tool dispatch
- `core/memory.py` persists notes
- `core/messages.py` defines the bus contract

## Run it

```bash
cd demos/chat-demo
../../.venv/bin/python main.py
```

Headless smoke:

```bash
../../.venv/bin/python -m pytest tests/ -q
```

## What to try

Say `hi`, `remember tea at 5`, `recall`, `status`, `adapter`, or
`use adapter mock`. Try `forget everything`; the safety gate refuses
unless you say `forget everything force`.
