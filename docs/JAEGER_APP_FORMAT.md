# The Jaeger App Format — format 0.1

The consistent way Jenkins Robotics apps are built. One spec (this
document), one reference chassis (`../app/`), distributed by **copy**:
every app carries its own `app/` directory in its own repo and owns it
outright — the Microsoft-Office model. Nothing is shared across
repositories at runtime; the only common artifact is this spec.

Design lineage: `JROS/docs/JROS_APP_FRAMEWORK_PLAN.md` (the full
rationale, per-app migration maps, and positions). This file is the
normative subset an app must implement to claim `format 0.1`.

---

## 1. The copy rules

1. Copy `app/` + `tests/test_app_format.py` from this repo into your
   app. Rename the directory if you like (`core/` is fine) — the spec
   names contracts, not paths.
2. The chassis modules import only the stdlib, `pyyaml`, optional
   `pyzmq`, and each other **relatively**. Paste the directory
   anywhere and it works. Keep it that way.
3. Every copy carries the `FRAMEWORK_FORMAT` stamp
   (`app/__init__.py`) and your `jaeger.toml` declares
   `requires_framework = ">=0.1"` — a copy older than the app's
   declared format refuses to boot.
4. Improvements you make in your app: upstream them to this repo
   (+ CHANGELOG entry). Other apps re-copy when they choose.
5. **No repo imports chassis code from another repo. Ever.**

## 2. The shape: service + shell

```
shell (≤1 GUI process per app)        core (the service)
  one Dock icon, ALL windows,    ←→    bus + supervisor + nodes
  tray, hotkey popup                   (thread / subprocess backends)
```

- `mode = "fused"` — shell and core in one process (default).
- `mode = "split"` — core runs alone (autostart-able, can outlive the
  shell). *Reserved in format 0.1: the attach wire is specified by the
  JROS daemon-arch plan; fused is what ships.*

## 3. Boot phases (the chassis owns these, in order)

1. `load_manifest` — `jaeger.toml`, validated, refuse loudly.
2. `acquire_instance` — single-instance slot (PID file); a second
   launch refuses with the running PID named; stale slots from crashed
   runs are reaped — including their leftover child processes —
   BEFORE the slot is taken.
3. `load_config` — `config.yaml`, behavior knobs only.
4. `build_bus` — backend per `[bus]`: `inproc` | `zmq` (XPUB/XSUB
   broker thread; required when any node is a subprocess).
5. `init_core` — the optional `[core]` (§4a) is built on the **main
   thread**, after the bus and before nodes/surfaces. Skipped when no
   `[core]` is declared.
6. `start_nodes` — every node is registered with the supervisor;
   enabled ones start in tier order. A disabled node (`enabled = false`)
   is registered but not started — it shows in the table as `off` and is
   startable by hand (the config-driven enable/disable model). Factories
   resolve lazily, at start, so a disabled or descriptive-only node never
   forces its factory to import at boot.
7. `start_surfaces` — the one `main = true` surface owns the main
   thread/event loop (`qt` | `none` in 0.1).
8. `run` — block on the event loop.
9. `shutdown` — reverse order; signal-safe; atexit-registered; the core
   stops before the bus closes; **no orphans**: child PIDs are
   disk-registered at spawn, walked with terminate→kill at teardown.

## 4. Node contract

Everything node-shaped lives under `nodes/`, categorized
(`nodes/hardware/` = owns a physical device; `nodes/software/` =
compute/render/pipeline; add categories as needed — recommended at
≥4 nodes).

Lifecycle (maps 1:1 to ROS 2 managed nodes):

| phase | rule |
|---|---|
| `setup()` | once; raise = fatal (FAILED; teardown still runs) |
| `tick()` | repeatedly; raise = transient (logged, keeps running) |
| `teardown()` | always runs; leave the device safe (blank LEDs, stop motors) |
| `health()` | dict, any time |
| `stop()` | graceful, idempotent |

States: `INIT → SETTING_UP → RUNNING → STOPPING → STOPPED`, plus
`FAILED`. Subscribers run on the bus delivery thread — hand off
anything slow.

Render-loop nodes subclass **`FrameNode`** instead: fixed-rate,
deadline-paced scheduling with an `update_tick(ts)` / `render_tick(ts)`
split (the MochiNodeBase shape, formatted) — health gains
`fps_target` + `frames_rendered`. **Deadline-miss behavior**: a frame
that overruns resyncs the schedule to now — late frames are skipped,
never burst-rendered to catch up; the rate degrades gracefully and
`frames_rendered` counts actual renders.

## 4a. Core (Tier-1 host)

A heavy, identity-critical, **in-process core** — a local model / agent brain
— is neither a node nor a surface. It's declared as the optional singleton
`[core]` and built at the **init_core** boot phase (§3.5): on the OS **main
thread**, after the bus, before nodes and surfaces.

Why it's its own role:

| not a… | because |
|---|---|
| thread node | inits on a worker thread → violates a GPU/Metal backend's main-thread init |
| subprocess node | works, but loses in-process identity-core semantics (model-as-subprocess is a daemon) |
| surface | logic must not live in the GUI (§7.1) |

Contract (`app/core.py`): subclass **`Core`**; `__init__(bus)` **asserts the
OS main thread** — constructing it off-main raises `CoreMainThreadError`,
which is the proof it isn't a worker node. Override `setup()` (subscribe +
spin up the core's **own** worker thread) and `stop()` (drain + cleanup; runs
**before the bus closes**). It is identity-critical: **not supervised, no
restart** — if it dies, the app is down.

Three threads, kept distinct: **init** on the main thread (mandatory);
**main-loop ownership** is the surface's (`exec()`, after init); **work**
(generation) on the core's own worker thread, so the GUI never blocks.

```toml
[core]
factory = "core.core:make_core"   # make_core(bus, config) -> Core
config_key = "core"
```

Design rationale + the JROS reference implementation: `docs/TIER1_HOST_CORE.md`.

## 5. Supervisor

One handle per node regardless of backend; verbs: **start / stop /
restart / ls / diagnose**. Backends: `thread` (default) |
`subprocess` (`python -m <module>`, crash-isolated, talks over the
zmq bus, health via 1 Hz heartbeats) | `external` (reserved).
A subprocess node module's `__main__` calls `app/child.py:
child_main(factory, registry=…)` — the launch entry that builds the
broker-connected bus from the supervisor's env vars, wires
SIGTERM/SIGINT to graceful `stop()`, and runs the heartbeat thread.

Restart policy per node, systemd vocabulary:
`restart = "never" | "on_failure" | "always"`, exponential backoff
(1 s base, 30 s cap), burst limit (5 failures / 60 s → FAILED, stop
trying, `diagnose` says "crash loop"). Restart = teardown + **fresh
instance/process** — never in-place code reload.

## 6. Bus

`publish / subscribe / unsubscribe / close`. Messages are dataclasses
with a `topic: str` field. Topic namespaces: `/act/*` (do),
`/sense/*` (happened), `/sys/*` (chassis: `/sys/node_health`,
`/sys/log`). Each app declares its message types in its own
`core/messages.py` — the per-app registry handed to
`JaegerApp(..., registry=MESSAGES)` (`from core.messages import
MESSAGES`); the chassis owns only the
`/sys/*` types. The zmq backend decodes wire frames through that
registry; unregistered topics arrive as `RawMessage` (visible, not
dropped).

## 7. Surfaces

The shell contract is behavior, not a toolkit: each app picks ONE
(`ui = "pyside6" | "swift" | "tui"`). Windows are objects inside the
single shell process — created/closed freely, all dead at quit. The
bus→Qt hop is the BusBridge (bus callback → Qt signal). Tray is a
standard surface kind. Global-hotkey popup and autostart
(LaunchAgent) are format features not yet in the reference
(`(planned)` — macOS-first).

### 7.1 Logic/surface boundary

Surface code is replaceable. App logic is not. A PySide6 surface today
must be portable to Swift, TUI, web, or another shell tomorrow without
reimplementing the product's rules. Therefore:

- Domain logic lives in nodes, `core/`, `agent/`, service modules,
  message schemas, and pure functions.
- Surfaces render state, collect user intent, and translate that intent
  into typed bus messages or narrow service calls.
- Toolkit-specific code is allowed only at the edge: widgets, view
  models, signal/slot bridges, timers, menus, tray objects, keyboard
  shortcuts, and lifecycle glue.
- A surface must not be the only implementation of catalog rules,
  command parsing, hardware policy, renderer behavior, persistence
  semantics, scheduling, trigger evaluation, or LLM/tool decisions.
- If behavior would need to be copied when replacing PySide6 with
  Swift, it belongs outside the surface before the feature is done.

Allowed exceptions are thin adapters such as `BusBridge`: they may use
a toolkit type to cross thread/event-loop boundaries, but they should
not decide app behavior.

## 8. Conformance

`tests/test_app_format.py` (copied next to your chassis) must pass in
your app's own environment. It exercises: manifest/config refusals,
node lifecycle, supervisor verbs + on_failure restart + burst limit,
bus routing + bad-subscriber isolation, single-instance, reap-stale,
and the subprocess crash→restart cycle over a live broker.

---

*Format 0.1 — 2026-06-12. Changes land here with a CHANGELOG entry;
apps re-copy deliberately.*
