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
.github/workflows/          # CI, CDK diff on pull requests, Deploy DEV (main), Deploy PROD (v*.*.* tag)
```

## Commands

| Command                                  | What it does                                                    |
| ---------------------------------------- | --------------------------------------------------------------- |
| `make install`                           | `uv sync --all-groups` and the pre-commit hook                  |
| `make format`                            | `ruff format` + `ruff check --fix`                              |
| `make typecheck`                         | `mypy` (strict) on the modules, `infra`, `tests` and `app.py`   |
| `make lint-arch`                         | import-linter: module independence and the hexagonal boundaries |
| `make conventions`                       | complexipy: cognitive complexity                                |
| `make test`                              | every test layer                                                |
| `make coverage`                          | unit + infra + integration, with the coverage floor             |
| `make package`                           | builds `dist/<module>/package` for every module                 |
| `make synth`                             | `cdk synth --quiet`, no AWS credentials needed                  |
| `make check`                             | format check, types, architecture, complexity, coverage, synth  |
| `make diff-dev` / `make diff-prod`       | `cdk diff` against the account, SSO profile                     |
| `make deploy-dev` / `make deploy-prod`   | owner only (`.claude/rules/workflow.md`)                        |
| `make deploy-github-stack-dev` / `-prod` | owner only: the GitHub Actions roles                            |

Tooling runs through mise (`mise exec -- <cmd>`) when `uv` or `node` are not on the `PATH`.

## Deploys

GitHub Actions deploys the `ModulithCore*-<env>` stacks; the local `make deploy-*` targets keep working.

- **Pull request:** "CI" runs the checks and every test layer; the "CDK diff" checks show the development
  and production diffs in the job summary.
- **Merge to `main`:** "Deploy DEV" builds the artifacts, runs the tests and deploys
  `ModulithCore*-development`.
- **Tag `v*.*.*` pushed by the owner:** "Deploy PROD" builds the artifacts, runs the tests, shows the diff
  and deploys `ModulithCore*-production`. AWS refuses the role to anyone else.
- **Replacements and deletions** fail in CI (`--require-approval destructive`): deploy them locally.

The roles live in `GithubAccessModulithCore-<env>` and are deployed only from a workstation, before the
first workflow run: `make deploy-github-stack-dev` and `make deploy-github-stack-prod`.
