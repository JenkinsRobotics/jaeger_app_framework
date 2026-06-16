# docs/ — your app's documentation

Project documentation that isn't the landing page (`site/`) or the
in-code docstrings: architecture notes, design decisions, how-to guides,
API references, runbooks.

Suggested starting points (delete what you don't use):

- `ARCHITECTURE.md` — how the app is put together: nodes, surfaces, the
  bus topics, and how `core/` services fit in. State which behavior is
  toolkit-neutral and which modules are only surface adapters.
- `guides/` — task-oriented how-tos for users or contributors.
- `decisions/` — short architecture decision records (ADRs), one per file.

> The landing page lives in `site/`. Keep user-facing marketing there;
> keep engineering docs here.
