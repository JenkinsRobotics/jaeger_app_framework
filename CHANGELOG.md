# CHANGELOG — Jaeger app format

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
