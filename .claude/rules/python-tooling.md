---
paths:
  - "**/*.py"
  - "pyproject.toml"
  - "modules/*/pyproject.toml"
  - "uv.lock"
---

# Python tooling

- A uv workspace: the root is a virtual project; each module is a member under `modules/<m>/` with the
  `src/` layout and the namespace package `modulith_core.<m>` (no `modulith_core/__init__.py`, a
  `py.typed` per module). The CDK code is the package `infra`. Never name a module `platform` (shadows
  the standard library).
- A module's runtime dependency: `uv add --package modulith-core-<m> <dep>`; anything else:
  `uv add --group infra|test|dev <dep>`. Commit `uv.lock`. Never `pip install`.
- When a new I/O library enters a module, add it to `forbidden_modules` of `Domain is pure` in
  `.importlinter` in the same change.
- `mypy --strict` clean. A `# type: ignore[code]` needs a one-line reason on the same line.
- `ruff format` and `ruff check` clean; line length 150.
