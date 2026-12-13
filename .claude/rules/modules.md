# Modules

This repo is a set of **independent modules** (person, catalog, …). Each module is a uv workspace member
with one hexagonal Python package, its own stacks, its own DynamoDB tables and one Lambda per use case. It
is deployed on its own.

## Boundaries

- A module **never imports another module**. import-linter's `independence` contract enforces it; every
  new module adds its line there.
  - **The one exception is the callee's internal client**, when the caller is waiting for the answer: only
    the caller's `adapter/outbound/internal/` imports the callee's `adapter/inbound/internal/`, and only its
    `lambdas` import the callee's `config` to build it. Each such edge is an `ignore_imports` line of the
    `independence` and `outbound` contracts (organizations reads the person this way).
- Modules talk only through:
  - **events** on the platform bus (`/avila-labs/<slug>/cdk-platform-infra/events/bus-arn`), produced from
    the owner's table stream by an EventBridge Pipe, never by application code, and consumed behind SQS
    with a dead-letter queue;
  - **read-only grants** on another module's table, its ARN read from SSM;
  - **a function ARN** read from SSM, only when an event cannot do it and the caller is waiting.
- A Lambda never invokes another Lambda to build a response.
- **An event carries its resource**, as its module stores it, and the reason in its `type`. The Pipe's input
  template is a `TypedDict` in the stack, so the event's shape is a class. Personal data in an event is an
  exception that needs a reason: it lands in every consumer's queue, dead-letter queue and logs.

## What a module exposes

- Its use-case Lambdas return a resource of their own, independent of the client.
- A module **registers its own routes** on the web HTTP API of `cdk-bff-subscriptions`, from the API and
  authorizer IDs that repo publishes in SSM, with `WebApiRoute` (`infra/web_api_route.py`), which refuses
  a route without an authorizer. Each module owns its path prefix (person: `/v1/people/*`; organizations:
  `/v1/organizations/*` and `/v1/people/me/organizations`; catalog: `/v1/values/*`, `/v1/plans/*` and
  `/v1/organizations/categories`, the one route under organizations' prefix).
- **Data rule:** what the user provides (a name, a contact email) comes in the body; facts about the user
  (`identityId`, `personId`, `orgId`, `role`) come only from the authorizer context
  (`requestContext.authorizer.lambda`). A `personId` that is missing, `null` or empty means "no person".

## Adding a module

1. `modules/<m>/pyproject.toml` (`name = "modulith-core-<m>"`, `module-name = "modulith_core.<m>"`) and
   `src/modulith_core/<m>/` with `py.typed` and the hexagonal packages; never a
   `modulith_core/__init__.py`.
2. Root `pyproject.toml`: the dependency, `[tool.uv.sources]`, `[tool.mutmut] source_paths`.
3. `mypy.ini` `mypy_path`, `ruff.toml` `src`, `.coveragerc.toml` `source`.
4. `.importlinter`: a line in `Modules are independent`.
5. `infra/stacks/<m>_data_stack.py` and `<m>_stack.py` (`ModulithCore<M>Data-<slug>`,
   `ModulithCore<M>-<slug>`), wired in `app.py` with `dist / "<m>" / "package"`, its functions added to the
   dashboard's. A module without tables (catalog) has no data stack.
6. Tests (`testing-strategy.md`): unit and integration under `tests/<layer>/<m>/`; its business cases in
   `tests/functional/test_<case>.py`; its tables, if any, in `tests/support/containers.py` (`TableName`,
   `_TABLE_NAMES`, `_build_data_stacks`) and its Lambdas in `_clear_wiring` of `tests/functional/conftest.py`;
   the module in the packaging test's parameters.
