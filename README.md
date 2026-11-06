# cdk-modulith-core

The core domain of avila-labs: one repository, independent modules. Each module is a hexagonal Python
package (`modulith_core.<module>`) with its own CDK stacks, DynamoDB tables and one Lambda per use case,
deployed on its own. Modules never import each other; they talk through SSM parameters, function ARNs and
events on the platform's event bus.

| Module     | Owns                                                        |
| ---------- | ----------------------------------------------------------- |
| `identity` | `identities`: the Cognito user behind a sign-in, `Register` |
| `person`   | `persons`: the person as the domain knows them              |

## Layout

```
app.py                      # every stack for every environment
infra/                      # CDK: config/ and stacks/
modules/<module>/           # one uv workspace member per module
  src/modulith_core/<module>/{domain,adapter,config,lambdas}/
scripts/build_artifact.sh   # one Lambda artifact per module in dist/<module>/
tests/                      # unit, integration, functional, packaging, infra
```

## Commands

| Command                                | What it does                                                    |
| -------------------------------------- | --------------------------------------------------------------- |
| `make install`                         | `uv sync --all-groups` and the pre-commit hook                  |
| `make format`                          | `ruff format` + `ruff check --fix`                              |
| `make typecheck`                       | `mypy` (strict) on the modules, `infra`, `tests` and `app.py`   |
| `make lint-arch`                       | import-linter: module independence and the hexagonal boundaries |
| `make conventions`                     | complexipy: cognitive complexity                                |
| `make test`                            | every test layer                                                |
| `make coverage`                        | unit + infra + integration, with the coverage floor             |
| `make package`                         | builds `dist/<module>/package` for every module                 |
| `make synth`                           | `cdk synth --quiet`, no AWS credentials needed                  |
| `make check`                           | format check, types, architecture, complexity, coverage, synth  |
| `make diff-dev` / `make diff-prod`     | `cdk diff` against the account, SSO profile                     |
| `make deploy-dev` / `make deploy-prod` | owner only (`.claude/rules/workflow.md`)                        |

Tooling runs through mise (`mise exec -- <cmd>`) when `uv` or `node` are not on the `PATH`.
