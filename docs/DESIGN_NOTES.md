# Design notes — the non-obvious calls

Decisions in this repo that look odd until you know why. Each was
deliberate; several were paid for in live bugs. (The full design
rationale lives in `JROS/docs/JROS_APP_FRAMEWORK_PLAN.md`; these are
the implementation-level calls the plan doesn't cover.)

## The editable wheel is empty on purpose

`pip install -e ".[dev]"` exists to build environments, not to make
the chassis importable. If `app` were installed into site-packages it
would shadow-risk every app's LOCAL chassis copy and quietly break
the copy model's core rule (nothing imports across repos). Hence
`bypass-selection = true` in `pyproject.toml` and the verification
that `import app` from a neutral cwd raises `ModuleNotFoundError`.
Apps resolve `import app` to their own directory, always.

## `core/messages.py` is per-app, not chassis

The chassis ships only the `/sys/*` message types it owns
(`NodeHealth`, `LogLine`). Everything else — `/act/*`, `/sense/*` —
is the app's domain vocabulary, declared in the app's
`core/messages.py` and handed to `JaegerApp(..., registry=MESSAGES)`
(`from core.messages import MESSAGES`). A chassis-global
registry would couple every app's wire format to the framework's
release cycle, which is exactly what the copy model exists to avoid.
Unregistered wire topics decode to `RawMessage` — delivered, not
dropped, so a missing registration is visible in the consumer.

## ZMQ publishes are lock-serialized

ZMQ sockets are not thread-safe, and nodes + tools publish from many
threads. Without the lock in `app/bus/zmq.py: ZmqBus.publish`,
concurrent `send_multipart` calls interleave frame pairs — a topic
frame from one message paired with the payload of another. This was
caught LIVE by the jros-demo smoke run (a LedCommand payload arrived
under `/act/speech`), not by review. Keep the lock.

## Thread nodes don't heartbeat; subprocess nodes do

Liveness for a thread node is direct: the supervisor holds the Node
object and reads its state. Liveness for a subprocess is indirect:
process poll + 1 Hz `NodeHealth` heartbeats published by
`app/child.py`. That's why the node table shows a health age only
for subprocess nodes — it isn't a gap, it's the honest split between
"I hold you" and "I observe you."

## Restart = fresh instance, never reuse

`ThreadHandle.restart()` builds a NEW node from the factory; a
torn-down Node object is never re-run (its state machine is spent
and its resources are closed). Same for subprocesses: a new Popen,
never a revival. In-place code reload (importlib) is deliberately
not offered — restart must be boringly debuggable.

## Tier 1 is `restart = "never"`

An identity-bearing node (the JROS agent) is not respawnable by
policy: a dead tier-1 means the app is over, not that a supervisor
should quietly mint a new identity mid-session. The supervisor
starts tier 1 first and stops it last (boot = tier order, teardown =
reverse).

## FrameNode resyncs on deadline miss

A render loop that falls behind must not burst-render to catch up
(that's how animation stutters become death spirals). `FrameNode`
advances a deadline schedule; if a frame overruns, the schedule
resyncs to "now" — late frames are skipped, the rate degrades
gracefully, `frames_rendered` counts what actually rendered.

## Surfaces are replaceable shells

The format deliberately keeps product logic out of GUI code. A
PySide6 surface is one presentation of the app, not the app itself;
a future Swift, TUI, web, or embedded panel should reuse the same
nodes, `core/` services, message contracts, command parsers, and
persistence semantics. Surface modules may own widgets, view models,
menus, tray objects, Qt signals, timers, and lifecycle glue. They
should not be the only place where catalog rules, renderer policy,
trigger evaluation, hardware behavior, or LLM/tool decisions exist.

## BusBridge survives Qt teardown

During quit, nodes publish their final states after Qt has deleted
the bridge's C++ object. The bridge's callbacks swallow that
window's `RuntimeError` (and `close()` unsubscribes outright) so a
clean quit is exception-silent. Found live in the jros-demo
offscreen walk.

## The demos bind distinct bus ports

7781/7782 (jenkins), 7783/7784 (jros), 7785/7786 (mochi) — so all
three run simultaneously during a walk. A real app picks its own in
`[bus]`.

## No msgspec, no `binary` dep group — yet

The plan reserves a binary codec; nothing imports msgspec today, so
neither the spec nor `pyproject.toml` mentions it as available.
No spec ahead of code — the group lands in the same change as the
codec.
