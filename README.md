## Jenkins Robotics
# Jaeger App Framework

## Project Information

Project Status : <mark style="background-color: gold"> &nbsp; IN PROGRESS &nbsp;</mark>  
Code Status : <mark style="background-color: green"> &nbsp; GOOD &nbsp;</mark>  
Development Status : <mark style="background-color: green"> &nbsp; ACTIVE &nbsp;</mark>  

&nbsp;

**The Jaeger app format** — the consistent way Jenkins Robotics apps
are built (JROS, Mochi, JP01-CC01, and whatever comes next). One
design system, many independent codebases: this repo holds the spec
and the reference chassis; every app **copies** `app/` into its own
tree and owns it. Nothing is imported across repositories, ever.

```
docs/JAEGER_APP_FORMAT.md   the spec (format 0.1) — the normative part
app/                        the reference chassis (the thing you copy)
tests/test_app_format.py    conformance tests (copied along with app/)
template/                   skeleton new-app (chassis + site + CI)
site/                       the landing page (GitHub Pages, served by Actions)
demos/app-demo/             ⭐ the format, generic: supervisor, crash
                               button, windows, tray
demos/jros-demo/            ⭐ JROS's shape: tier-1 agent (chat with
                               Lilith-demo), full folder map — agent/
                               nodes/ core/ hardware/
demos/mochi-demo/           ⭐ Mochi's shape: FrameNode renderer
                               subprocess, Library + MochiScript,
                               mini window, baseline companion agent
demos/chat-demo/            ⭐ simple agentic chat app: tools, safety,
                               memory, adapter slots, PySide shell
CHANGELOG.md                what changed per format version
```

Design rationale, per-app migration maps, and the decisions behind all
of it: `JROS/docs/JROS_APP_FRAMEWORK_PLAN.md`.

## Try the demos

```bash
cd demos/jros-demo          # JROS's shape — chat, avatar, supervisor
../../.venv/bin/python main.py

cd demos/chat-demo          # simple agentic chat app
../../.venv/bin/python main.py

cd demos/app-demo           # the format, generic
../../.venv/bin/python main.py
```

(Each demo's README has its tour. Both can run at once — distinct
bus ports.)

Setup (already done if `.venv/` exists):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"   # everything: demos + tests + lint
# or, minimal chassis deps only:     pip install -e .
# or, chassis + ZMQ bus backend:     pip install -e ".[zmq]"
```

Dependencies are declared in `pyproject.toml` (the chassis's only
hard dep is pyyaml — the optional groups make the "stdlib + pyyaml +
optional pyzmq" contract installable). The editable install is an
**empty wheel on purpose**: `import app` always resolves to each
app's own chassis copy, never to site-packages.

Tests:

```bash
.venv/bin/python -m pytest tests/ -q                  # conformance (24)
cd demos/app-demo  && ../../.venv/bin/python -m pytest tests/ -q
cd demos/jros-demo && ../../.venv/bin/python -m pytest tests/ -q
cd demos/chat-demo && ../../.venv/bin/python -m pytest tests/ -q
```

## Make a new app

1. Copy `template/` to your new repo; copy `app/` and
   `tests/test_app_format.py` in next to it.
2. Fill `jaeger.toml` (structure: nodes, surfaces, bus, event loop)
   and `config.yaml` (behavior knobs).
3. Write nodes under `nodes/<category>/` (hardware / software / …),
   surfaces under `surfaces/`. Keep reusable product logic in nodes,
   `core/`, `agent/`, or pure services; surfaces are replaceable
   toolkit shells.
4. `python main.py`. Conformance tests must pass in your venv.

Status (2026-06-12): format 0.1. Fused mode + thread/subprocess
backends + qt/none event loops are real and tested; split mode,
autostart, hotkey popup, and the `external` backend are specified in
the plan but reserved — they land in a future format version.

&nbsp;
## Support

Did this project help you? Consider supporting!

Consider Subscribing: https://www.youtube.com/@Jenkins_Robotics <br>
Patreon ➔ https://www.patreon.com/JenkinsRobotics <br>
Venmo ➔ https://venmo.com/u/JenkinsRobotics <br>

&nbsp;
## Links

SUPPORT US ►

Consider Subscribing: https://www.youtube.com/@Jenkins_Robotics<br>
Patreon ➔ https://www.patreon.com/JenkinsRobotics <br>
Venmo ➔ https://venmo.com/u/JenkinsRobotics <br>


FOLLOW US ►

Discord ➔ https://discord.gg/sAnE5pRVyT <br>
Twitter ➔ https://twitter.com/j <br>
Instagram ➔ https://www.instagram.com/jenkinsrobotics/ <br>
Facebook ➔ https://www.facebook.com/jenkinsrobotics/ <br>
GitHub ➔ https://jenkinsrobotics.github.io <br>
