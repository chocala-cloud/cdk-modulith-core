---
paths:
  - "tests/**"
---

# Testing conventions

The invariants every test in this repo keeps. Tests for a production change are written after the owner
approves its `cdk diff` (`workflow.md`).

## Layers

| Layer       | Directory / marker                  | What it tests                                                                                                | Doubles                                                                                        |
| ----------- | ----------------------------------- | ------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------- |
| unit        | `tests/unit` / `unit`               | models, use cases, config, inbound adapters with event fixtures                                              | hand-written `Protocol` stubs from `tests/support/<module>/stubs.py`                           |
| integration | `tests/integration` / `integration` | **one** outbound adapter against its real technology                                                         | DynamoDB Local (testcontainers); the real boto3 client against `pytest-httpserver` for Cognito |
| functional  | `tests/functional` / `functional`   | real `AppConfig.load` → real adapters → `handler`                                                            | same as integration; only the endpoints change                                                 |
| packaging   | `tests/packaging` / `packaging`     | each `dist/<module>/package`: only its module, no build dependencies, arm64, sizes, the Lambda runtime (RIE) | Docker; `PACKAGING_REQUIRE=1` turns a skip into a failure                                      |
| infra       | `tests/infra` / `infra`             | the synthesised templates and the validation in `infra/config/`                                              | none: synth is pure                                                                            |
| mutation    | `make mutation`                     | that the tests notice changes                                                                                | mutmut (`--max-children 1` for CDK code)                                                       |

import-linter keeps the layers independent of each other, and `tests.unit` free of I/O libraries and of
`modulith_core.*.lambdas`.

## Naming and structure

- A test module mirrors its module: `tests/<layer>/<module>/<path>/test_<file>.py` for
  `modules/<module>/src/modulith_core/<module>/<path>/<file>.py`; `tests/infra/<path>/test_<file>.py` for
  `infra/`. Each declares `pytestmark = pytest.mark.<layer>`.
- Test name: `test_<subject>_<behaviour>` in plain English. Never `test_should_*`, never a number, never a
  layer suffix: the marker says the layer.
- One behaviour per test, arrange / act / assert separated by a blank line.
- Tests are independent of order: pytest-randomly shuffles them on every run.
- `@pytest.mark.parametrize` gets `ids=` when the values do not explain the case.

## Inputs and expected values

- **Never build an incoming event in Python**: load `tests/<layer>/events/*.json`. `tests/unit/test_event_fixtures.py`
  validates every fixture whose name starts with a known prefix against its Powertools model (`http_api_v2`,
  `sqs`).
- Config objects come from the factories in `tests/support/factory/` (`create_config`), keyword-only, with
  `TEST_*` defaults. A rejection test passes the bad value to the factory.
- Expected outputs are written **literally** (an SSM path, an IAM statement, a response body), so the test
  pins the contract instead of recomputing it.
- Clocks and ID generators are injected: tests pass fixed values.

## Doubles

- Unit tests use hand-written stubs that subclass the port and record what they received.
  `unittest.mock` only to assert that something was **not** called.
- **Never mock a boto3 client** to assert what it sends: DynamoDB rejects what a mock accepts. Stateless
  calls go to the real client against `pytest-httpserver`; stateful ones to DynamoDB Local.
- **The test table comes from the synthesised template** (`tests/support/dynamodb.py`): one source of truth
  for keys, indexes and streams. The container is session-scoped; each test gets its own table.
- `monkeypatch.setenv` only in `tests/functional`, where `os.environ` is the seam; a fixture clears each
  Lambda's `_build_port` cache around every test.

## Infra tests

- Build apps with `tests.support.cdk_app.create_app()` (feature flags from `cdk.json`), never a bare `App()`.
- The synthesised `Template` is a function-scoped fixture; never `scope="module"` (mutmut maps mutants to the
  tests that build the stack).
- Each stack module has `test_logical_ids_never_change` with the exact set of logical IDs.
- A published contract (the SSM parameters a stack writes) is asserted by exact equality; the parameters it
  reads, by the exact set of their defaults.
- Every cloud-only property is asserted: IAM actions and resources (no `*` except `dynamodb:ListStreams`),
  `DeletionPolicy`/`UpdateReplacePolicy`, deletion protection, point-in-time recovery, streams, queue
  redrive, event patterns, pipe filters and templates.
- `resource_count_is` pins the count of each resource type a stack owns.
- Every `handler=` string resolves with `importlib` + `getattr`.

## Assertions

- Plain `assert`; structured template matchers (`has_resource_properties`, `find_resources`,
  `resource_count_is`, `Match.object_like`); no substring checks on `to_json()`.
- Never wrap `has_resource_properties` in `Match.not_`. Every negative or enumerating assertion carries a
  guard proving its subject was found (`assert policies, "no policy on the role"`).
- `pytest.raises` always has `match=`.
- `xfail` only with `strict=True` and a `reason`. Never `skip` to make a build pass (packaging skips only when
  Docker or the artifact is missing, and fails under `PACKAGING_REQUIRE=1`).

## Not covered locally

Verified after `make deploy-dev`, never claimed by a local test: IAM enforcement; `AdminGetUser` against
the real user pool; the Pipe's filter and input template; delivery by the rule on the platform bus; the
BFF's routes to these Lambdas.

## Red tests, coverage and mutation

- A red test means the expectation is suspect first: re-derive it from the real output. Never relax an
  assertion, widen a matcher or skip to turn it green.
- A production change repairs the tests it breaks; a deleted resource deletes its assertions.
- Coverage stays at or above `fail_under` (a ratchet: raise it, never lower it).
- Surviving mutants on changed lines are killed with a test or justified in the PR.
