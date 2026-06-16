# Tier-1 Host/Core — the format's core role

**Status:** ADOPTED in format 0.1 — the `[core]` role (`app/core.py`, spec
§4a). Reference implementation: JROS. This note is the design rationale.

Format 0.1 has two first-class runtime roles: **node** (§4) and **surface**
(§7), and §3 hard-codes "the `main = true` surface owns the main loop." That
model is **incomplete for local-first AI apps** whose model runtime must
initialize on the OS main thread and is identity-critical. This note defines the
missing role. It is a **format role**, not an app-specific workaround.

## 1. The gap

A **local model core** (the LLM/agent brain) is neither a node nor a surface when:

- its backend must **initialize on the OS main thread** — e.g. llama.cpp's Metal
  device init dies on a worker thread with no Python traceback, and
- it is **identity-critical** — if it dies, the app is down; it is not a
  restartable worker.

Forcing it into the existing roles is wrong on every axis:

| Model it as… | Why it breaks |
|---|---|
| thread node | inits on a worker thread → violates the main-thread GPU/backend constraint |
| subprocess node | works, but changes memory-sharing / latency / lifecycle and loses "in-process identity core" semantics (and a model-as-subprocess *is* the daemon JROS deliberately dropped) |
| `on_failure` restart | wrong policy for a Tier-1 brain — its death is host-fatal, not a restart event |
| surface | wrong — model/agent logic must not live in the GUI (§7.1) |

The template is not *wrong* — it faithfully implements the format it defines. The
format's *model* doesn't cover this case, and `jros-demo` masked it by stubbing the
agent with a rule-based stand-in (which, being light, runs fine as a thread node).
The one app the format is named around needs a role the format lacks.

## 2. The role: Tier-1 Host/Core

A first-class role, distinct from node and surface:

- **initialized before surfaces** (and before worker nodes that depend on it)
- **may require the OS main thread** to initialize
- **owns identity-critical in-process services** (the model/agent; state-of-record)
- **is not restartable like a worker** — its failure is host-fatal
- **publishes / subscribes on the same bus** as nodes and surfaces
- **surfaces attach to it (via the bus) but do not own it**
- **worker nodes are supervised around it**, not above it

## 3. Three threads, kept distinct

"Main-thread core" conflates three separate concerns. The format must keep them apart:

| Concern | Who owns it | Constraint |
|---|---|---|
| **Init thread** | the core | MUST be the OS main thread (hard — Metal/GPU device init) |
| **Main-loop owner** | the **surface** (`Qt.exec()`) | takes the main thread *after* core init |
| **Work thread** | the core's worker | generation runs off the main thread, serialized by a lock |

So **"Tier-1 Host/Core" means main-thread-INITIALIZED, not main-loop-owning.** The
common, working pattern is: **init on the main thread → hand the main thread to the
surface event loop → do the heavy work (generation) on a worker thread.** Surfaces
never block on the core; they receive results as bus events. This is viable because
backends like llama.cpp permit **inference on a worker thread after main-thread
init** (JROS's cron + deep-think runners already do exactly this, under a model lock).

## 4. Boot phases (revised — extends §3)

Insert the core between the bus and the workers:

```
main thread:
  1. acquire instance (single-instance lock)
  2. load config
  3. init bus
  4. init broker          (if any node is a subprocess)
  5. init HOST/CORE       ← NEW — on the main thread; identity-critical services up
  6. start nodes          (workers around the core; may receive a handle to it)
  7. start surfaces       (the main=true surface owns the main loop; attach via bus)
  → enter the surface event loop
  → quit: stop workers → drain/stop the core → close surfaces → close bus → core cleanup
```

The core inits at phase 5 — after the bus exists (so it can publish), before nodes
(which may depend on it) and surfaces (which must not take the main thread until
init is done).

## 5. Generation strategies (backend-dependent)

Once initialized on the main thread, how does the core work while a surface owns the loop?

- **(A) Worker path — preferred / default.** Generation on a worker thread under a
  lock; results return as bus events. Works when the backend permits post-init worker
  inference (llama.cpp/Metal does). **This is what JROS uses.**
- **(B) Cooperative main-thread path — fallback.** If a backend pins *both* init and
  inference to the main thread, the core must yield the main loop cooperatively
  (callbacks / timers / incremental steps) so the surface stays responsive. Harder;
  only for backends that demand it.

## 6. Conformance: prove the constraint

The demo + conformance test must *exercise* the main-thread requirement, not dodge it.
A **fake core** is enough — no real model needed:

```python
class FakeMainThreadCore:
    def __init__(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError("Tier-1 core must initialize on the OS main thread")
        # ...pretend to load weights...
```

Conformance asserts:
- constructing the core on a worker thread **raises** (so it cannot be a thread node),
- the chassis inits the core **before** any surface,
- surfaces reach the core only through the bus.

A demo (`demos/host-core-demo/`, or a revised `jros-demo` that stops stubbing the
brain) that boots this fake core proves the template carries the pattern.

## 7. Naming implication

This role also resolves a naming mismatch: the thing that owns the process, the main
thread, and the Tier-1 core is the **real app** — it should be `JaegerApp`. What is
called `JaegerApp` today (`app/app.py`) is really the **node/surface manifest runner**
and should be renamed (e.g. `ChassisRunner`). The host/core role and the rename are
the same gap seen twice.

## 8. Reference implementation (JROS)

JROS is the proving ground:

- `jaeger_os/core/host.py` — `JaegerApp` (the Tier-1 host): boots the model on the
  main thread, then bus → core bus-face → Qt surfaces → `exec()` → teardown (drains
  the in-flight turn before model cleanup).
- `jaeger_os/agent/loop/bridge.py` — `AgentBridge` (the core's bus face): subscribes
  `ChatMessage`, runs the real turn on a worker thread under the model lock, publishes
  `ChatReply`. Host-owned, **not** a supervised node.

Promote the role into the normative format only after this hardens — but record the
gap now so it isn't re-forgotten.
