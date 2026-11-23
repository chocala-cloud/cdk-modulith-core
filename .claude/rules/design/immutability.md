---
paths:
  - "modules/**/*.py"
  - "infra/**/*.py"
  - "tests/**/*.py"
  - "app.py"
  - "docs/**/*.md"
---

# Immutability

- Config and value types are `@dataclass(frozen=True)`. Never a mutable dataclass, never `__setattr__`
  tricks.
- Collections inside them are `tuple`, never `list` or `dict` (a frozen dataclass holding a `list` is
  still mutable). Both checked in production code (`mutable-dataclass`); test stubs record what they
  receive, so they are mutable.
- To "change" one, build a new instance: `dataclasses.replace(waf, rate_limit=500)`, or a factory
  call with the override (`create_waf(rate_limit=500)`).
- Module-level config (`environments`) is read, never mutated.
- Tests never mutate a shared fixture or a module-scoped `Template`; they build their own variant.
