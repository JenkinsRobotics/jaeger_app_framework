# Mochi Demo — Mochi's shape on the Jaeger app format

Mochi is the companion reference: a frame-rate renderer, a baseline
agent loop, plugins, a broker, and a companion GUI. This demo shows
where each piece of the real Mochi lands on the format — and that the
chassis absorbs Mochi's host layer (`main.py`, plugin registry, host
monitor, broker) without losing the patterns that made Mochi good.

## GUI/core boundary

The companion in `surfaces/` is intentionally replaceable. It owns
PySide widgets, pixmaps, windows, and bus subscriptions. Reusable
behavior lives outside the GUI: `agent/` owns chat/persona/tool flow,
`core/messages.py` owns bus contracts, `core/demo_logic.py` owns
Library command helpers, and `nodes/software/animation.py` owns pixels.
A future Swift companion should call the same core behavior and publish
the same message contracts.

## Run it

(First time? Install from the repo root: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"` — see ../../README.md.)

```bash
cd demos/mochi-demo
../../.venv/bin/python main.py
```

## The folder map (real Mochi → this demo → format concept)

| Real Mochi | Here | What it is in the format |
|---|---|---|
| `main.py: run_host()` (load config → monitor → broker → spawn plugins → poll → teardown) | `app/` (the chassis copy) | **The chassis IS Mochi's host, generalized.** Boot phases replace the hand-rolled sequence |
| `config.yaml` `plugins:` list (`id/module/cwd/enabled`) | `jaeger.toml` `[[node]]` entries | The manifest. Mochi keeps plugin-style node declaration, and the agent is now a tier-1 baseline node |
| `core/plugin_registry.py` (PluginSpec → Popen) | the supervisor's subprocess backend | Same launch shape, plus restart policy + backoff + diagnose Mochi never had |
| `core/host_monitor.py` (SUB cache + REP queries) | `app/health.py` HealthCache | Chassis-owned; the node table reads it |
| `transport/broker.py` (XPUB/XSUB proxy) | `app/bus/zmq.py` Broker | Chassis-owned — Mochi proved this topology; the format canonized it |
| `transport/node_base.py: MochiNodeBase` (`_update_tick`/`_render_tick`, fps, health payloads, ctrl PULL socket) | `app/node.py: FrameNode` | **The formatted MochiNodeBase**: same update/render split, deadline-paced fps, health gains fps/frames. The per-node ctrl socket retires — supervisor verbs replace `node <id> quit` |
| `nodes/animation/node.py: AnimationNode(MochiNodeBase)` | `nodes/software/animation.py: AnimationNode(FrameNode)` | A SUBPROCESS (Mochi's model — crash-isolated renderer) with modes + the script player |
| MochiScript / the Library (`TYPE=mscripts`) | `scripts/*.mscript` + the Library panel | Working mini: `mode` / `wait` / `loop` |
| `agent/` | `agent/loop`, `agent/tools`, `agent/prompts`, `agent/personas`, `agent/adapters` | Baseline companion agent, pulled forward from the JROS shape: chat in, reply + emotion intent out |
| `gui/mochi_companion.py` (Library + Home + Settings) | `surfaces/companion.py` | THE shell (`main = true`): display, Library, node table ("Active nodes" card), Settings (brightness), log |
| the mini window (`build_mini_window` — moved in-process for one Dock icon) | `surfaces/companion.py: MiniWindow` | An in-shell child window — Mochi's own call, canonized by the format |
| `transport/topics.py` (dotted byte topics, `node.<id>.health`) | `messages.py` (`/act /sense /sys`) | One topic vocabulary; health rides `/sys/node_health` |

## What to try

1. **Watch it boot** — the display is already animating (rainbow);
   the animation node is a real subprocess (Activity Monitor).
2. **The Library** — Rainbow / Scanner / Pulse / Sparkle / Off; the
   display follows instantly. The frame counter shows the live seq.
3. **MochiScript** — pick `demo`, Run: the script cycles modes on a
   timer (`mode`/`wait`/`loop`). Stop freezes it on the current mode.
   Diagnose the animation node mid-script — health shows
   `script: demo`.
4. **Brightness** — the Settings slider, applied node-side, live.
5. **Open Mini Window** — Mochi's signature: a small always-on-top
   display. Open several; they're all windows of the ONE app
   (one Dock icon); each closes independently; quit closes all.
6. **The agent row** — runs as tier 1 (`restart = never`). Publish chat
   on `/act/chat` and it replies on `/sense/chat_reply` while publishing
   `/act/emotion`; happy becomes sparkle, sad becomes a blue pulse,
   angry becomes scanner, curious becomes rainbow.
7. **Restart the renderer** — select `animation`, Restart: the
   subprocess dies and returns (new pid in Diagnose), the display
   blanks for a beat and resumes. Mochi's on/off/restart instinct,
   now with backoff + crash-loop protection.
8. Tray quit → everything (windows, minis, renderer subprocess,
   broker) dies together; second launch while running is refused.
