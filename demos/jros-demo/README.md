# JROS Demo — JROS's shape on the Jaeger app format

This demo answers one question: **where does everything in JROS live
once it's on the format?** Every folder below is the real JROS folder
in miniature — working where it matters (the agent pipeline, the
supervisor, memory, safety), an honest stub where a stand-in is
enough (model adapters, the hardware toolbox).

## GUI/core boundary

JROS is the clearest version of the rule: the PySide surface in
`surfaces/` is a shell over the agent, avatar, node table, tray, and
logs. Durable app behavior lives outside the GUI: `core/memory.py`,
`core/safety.py`, `core/models.py`, `agent/`, `nodes/`, and the typed
bus contracts in `core/messages.py`. Replacing the surface with Swift
should not move memory, safety checks, tool dispatch, or node behavior
into the GUI layer.

## Run it

(First time? Install from the repo root: `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"` — see ../../README.md.)

```bash
cd demos/jros-demo
../../.venv/bin/python main.py
```

## The folder map (real JROS → this demo → format concept)

| Real JROS (`jaeger_os/…`) | Here | What it is in the format |
|---|---|---|
| `agent/loop/jaeger_agent.py` | `agent/loop/agent.py` | **Tier 1 — the identity.** A NODE like everything else, but `tier = 1`, `restart = "never"` (crash = identity gone). Rule-based here; the skeleton (inbox → think → tool dispatch → reply → memory) is the real one |
| `agent/adapters/` (anthropic, mlx, llama.cpp…) | `agent/adapters/` | Stub — marks the slot where model calls replace the rule table |
| `agent/tools/` + `agent/schemas/tool_registry.py` | `agent/tools/registry.py` | **Working mini.** Tools act by PUBLISHING on the bus; nodes do the work. led / motor.jog / motor.stop / motor.crash / node.status / memory.remember / memory.recall |
| `agent/prompts/` + `agent/personas/lilith/` | `agent/prompts/`, `agent/personas/` | Stub — persona reply where the LLM would answer |
| `nodes/base.py`, `transport/` | `app/` | **The chassis copy** (Node, bus, supervisor, manifest — the format itself) |
| `nodes/software/animation/` (the Tier-3 reference) | `nodes/software/animation_sim.py` | Working mini — agent state → avatar face the GUI renders |
| `nodes/{audio_session,stt,tts}` + whisper/kokoro plugins | `nodes/software/voice_sim.py` | Working mini of both seams: 🎤 → `/sense/transcript` in, `/act/speech` → 🔊 out |
| `nodes/hardware/{motor,light,vision}` | `nodes/hardware/{motor_sim,led_sim}.py` | Working minis; **motor is a SUBPROCESS** (crash-isolated, supervised — the JP01/humanoid pattern) |
| `hardware/` (Transport/Protocol/Link/Package/EStop — shipped, 56 tests; renames to `middleware/` with the nodes reorg) | `middleware/` | **Middleware, not device control** (operator naming, 2026-06-12): transports, protocols, links, the topology loader — it connects nodes to devices, it never IS the controller. Deliberately OUTSIDE nodes/; the end devices are driven by `nodes/hardware/*` |
| `core/memory/` | `core/memory.py` | **Working mini** (JSONL turns + notes; state-of-record lives in Tier 1, never in nodes) |
| `core/safety/permissions.py` (6 tiers) | `core/safety.py` | **Working mini** — one visible rule: `crash motor` refuses without `force`, checked before tool dispatch, exactly where the tier check sits |
| `core/models/` | `core/models.py` | Stub |
| `interfaces/{tui,rich_tui,tray}` + `apps/JROS-Avatar` | `surfaces/` | **Tier 4** — surfaces of ONE shell process (chat+avatar window, tray). The Swift avatar = an external shell over the attach wire, in real JROS |
| `daemon/` | — | `mode = "split"` (reserved): the daemon-arch plan's jurisdiction. This demo runs fused |
| `topics.py` | `messages.py` | Same `/act` `/sense` `/sys` vocabulary, dataclass messages |
| `main.py` (~4000 lines) | `main.py` (~50 lines) | The point: the manifest + chassis absorb the boot plumbing |

## What to try

1. **Say “hi”** — Lilith-demo answers; the avatar flips 🙂→💭→🙂
   (agent state → animation node → GUI, the real seam).
2. **“led red”, “jog 60”, “stop”** — chat → tool → bus → node → sim
   hardware. Jog auto-stops after 2 s (the MC01 firmware clamp).
3. **🎤 voice…** — publishes `/sense/transcript` (whisper's seam);
   the agent treats it exactly like typed chat, and every reply also
   goes out `/act/speech` — watch the voice node log 🔊.
4. **“status”** — the agent reads its `/sys/node_health` cache
   (subprocess nodes heartbeat; thread nodes report via the table).
5. **“crash motor”** — refused: the safety gate wants explicit intent.
   **“crash motor force”** — the motor SUBPROCESS dies; watch the
   supervisor restart it (restarts column, new pid) while Lilith, the
   LED, and the GUI never blink. Tier 1 vs tier 3, lived.
6. **“remember tea at five”, then “recall”** — Tier-1 memory,
   persisted in `.run/memory.jsonl`. Quit, relaunch, `recall` again —
   still there.
7. **Stop the `led` node** (table → Stop), then “led blue” — the
   command goes nowhere (node off, agent unbothered). Start it again.
8. Tray quit → everything dies together; `ps aux | grep motor_sim`
   is empty; second launch while running is refused.
