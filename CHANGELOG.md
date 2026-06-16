# CHANGELOG — Jaeger app format

## format 0.1 — Tier-1 `core` role (2026-06-15)
- **New runtime role: `[core]`.** A heavy, identity-critical, in-process core
  (a local model / agent brain) that **initializes on the OS main thread**,
  before nodes/surfaces, and is **not supervised** (no restart). Adds
  `app/core.py` (`Core` ABC + `CoreMainThreadError`, main-thread-init
  assertion), a `[core]` manifest section (`app/manifest.py:CoreSpec`), and an
  `init_core` boot phase between the bus and nodes (`app/app.py`); `core.stop()`
  runs before the bus closes. Optional → existing apps/manifests are unchanged.
  Conformance (`tests/test_app_format.py`) asserts main-thread init, boot order
  (core before nodes), and that a core is not a supervised node. The template
  ships an example `core/core.py`; the **jros / mochi / chat** demos move their
  stubbed tier-1 agent from a `[[node]]` to a `[core]` — matching real JROS
  (`jaeger_os/core/host.py`). Rationale: `docs/TIER1_HOST_CORE.md`; spec §4a.

## format 0.1 — layout + behavior pass (2026-06-14)
- **Messages move to `core/`.** The per-app registry now lives at
  `core/messages.py` (`from core.messages import MESSAGES`), not at the
  repo root. `core/` becomes a standard app folder — it always holds
  `messages.py`, plus optional shared services (memory, safety, models).
  Applied to the chassis spec, the template, and all three demos.
- **Disabled nodes are registered, not skipped.** `enabled = false`
  nodes now appear in the supervisor table as `off` and are startable by
  hand (the config-driven enable/disable model). Thread-node factories
  resolve lazily (at start, not boot), so a disabled or descriptive-only
  `[[node]]` never forces its factory to import. (Previously the chassis
  skipped disabled nodes entirely, which made them invisible to `ls()`.)

## format 0.1 — 2026-06-12
- Initial format: chassis (app.py, node.py, supervisor.py, manifest.py, config.py, bus/, surfaces.py, health.py, logging.py, child.py), conformance tests, demo app.

### additions during 0.1 (pre-release)
- FrameNode: render-loop Node specialization (update/render split, deadline-paced fps) — the formatted MochiNodeBase. Added for the Mochi demo.
- bus/zmq.py: publish() lock-serialized (ZMQ sockets are not thread-safe; frame-interleave bug live-caught by the jros-demo).
- surfaces.py: BusBridge teardown-safe + closeable.

### 0.1 polish pass (release-readiness, 2026-06-12)
- LICENSE: Apache-2.0 (ROS-ecosystem norm; broad adoption without copyleft drag).
- .github/workflows/conformance.yml: lint + conformance + all three demo suites; py 3.11/3.12 × macOS/Ubuntu. Authored + YAML-validated; runs once the repo has a remote.
- CONTRIBUTING.md: copy-model governance (upstream-then-recopy, version-bump rules, changelog format).
- docs/DESIGN_NOTES.md: the non-obvious calls (empty wheel, per-app messages.py, zmq publish lock, heartbeat split, FrameNode resync, tier-1 restart=never).
- Spec §4: FrameNode deadline-miss behavior specified (resync, skip — never burst). §5: documented app/child.py as the subprocess launch entry (implemented since the initial commit; was under-documented). §6: documented messages.py as the per-app registry.
- template/: gains messages.py (per-app registry starter) wired through main.py.
- .gitignore: ruff/egg-info/dist/build/coverage artifacts.
- pyproject.toml: license metadata (Apache-2.0).

### 0.1 patch (2026-06-14)
- app/app.py: ``boot()`` handles empty ``config = ""`` cleanly.
  Previously ``self.root / self.spec.config`` resolved to the root
  directory itself when config was empty, which ``.exists()`` happily
  returned True for, and then ``load_config(<dir>)`` raised
  FileNotFoundError. Surfaced when JROS adopted the format — JROS
  uses per-instance configs and has no root-level config.yaml.
  Fix re-copied into demos/{app,jros,mochi}-demo/app/app.py so the
  demo suites stay in sync with the reference.


### 0.1 patch (2026-06-14) — disabled-nodes skip
- app/app.py: ``_start_nodes`` skips disabled [[node]] entries
  entirely (no handle creation, no factory resolve). Lets a manifest
  carry descriptive-only [[node]] entries with empty / planned
  factory strings — declares the topology without forcing the
  chassis to import code that isn't there. VoiceLLM caught this
  in Phase C: it has descriptive [[node]] entries (orchestrator,
  llm, tts, stt) that aren't chassis-supervised; the chassis was
  rejecting the manifest because resolve_ref(planned_factory)
  raised ImportError.
- Re-copied into demos/{app,jros,mochi}-demo/app/app.py.
