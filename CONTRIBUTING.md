# Contributing — governance for a copy-distributed format

This repo is not a library. Apps don't import it; they **copy**
`app/` (+ the conformance tests) and own the copy. That makes
governance different from a normal package — these are the rules
that keep the copies honest.

## How a fix flows (upstream-then-recopy)

1. You hit a bug or improvement **inside an app's chassis copy**.
   Fix it there first — your app should never wait on this repo.
2. **Upstream it**: port the fix to the reference `app/` here, make
   the conformance suite (and demo suites) green, and add a
   `CHANGELOG.md` entry naming the changed module(s).
3. **Propagate deliberately**: other apps re-copy the changed
   module(s) when they choose, guided by the changelog — a targeted
   diff, not an archeology dig. After re-copying, run the copied
   `test_app_format.py` in that app's own venv.
4. The demos in this repo re-copy **in the same commit** as the
   reference change — they must never drift from the reference they
   sit next to.

## When the format version bumps

- **Additive** (new class, new optional manifest key, new optional
  dep group): stays within the current version; record under the
  "additions during 0.x" changelog section.
- **Contract-breaking** (changed boot order, renamed manifest key,
  changed Node lifecycle semantics): bump the format version
  (`FRAMEWORK_FORMAT` in `app/__init__.py` + the spec header), give
  the changelog entry a migration note. Pre-1.0, breaking changes
  are allowed but never silent.
- An app declares what it implements via
  `requires_framework = ">=X.Y"`; a chassis copy older than the
  app's declaration refuses to boot — that's the version contract.

## Hard rules (from the standing project rules)

- **No spec ahead of code.** Nothing enters the spec, the manifest
  schema, or `pyproject.toml` before the code that implements/uses
  it. (Example: there is no msgspec dep group because nothing
  imports msgspec yet.)
- **Chassis copy-ability.** `app/` modules import only the stdlib,
  pyyaml, optional pyzmq, and each other relatively. No imports from
  the host app, ever. The conformance suite is the check.
- **No behavior change without green suites** — conformance + all
  three demos (CI runs exactly this).
- **Changelog format**: one bullet per change, module path named,
  one line of why. Breaking entries start with `BREAKING:` and
  include the re-copy instruction.

## Demos

A demo exists to be *walked* — every feature it demonstrates must be
reachable from its README's numbered tour. If you add a chassis
feature, add it to a demo or it isn't demonstrated.
