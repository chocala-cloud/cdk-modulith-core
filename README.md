# cdk-modulith-core

[![CI](https://github.com/chocala-cloud/cdk-modulith-core/actions/workflows/ci.yml/badge.svg)](https://github.com/chocala-cloud/cdk-modulith-core/actions/workflows/ci.yml)

The domain of [Chocala](https://github.com/chocala-cloud/ai-product-engineering-context) as a modular
monolith: one repository of independent Python modules, each with its own AWS CDK stacks, DynamoDB tables
and one HTTP function. Today it holds the person, organizations and catalog modules.

## Why it exists

Chocala is a SaaS where the members of an organization recognise each other with kudos. Its business
rules live here, one module per part of the domain: person, organizations and catalog today, and
subscriptions, billing and kudos as the product grows. Each module is a future service. Keeping them in
one repository keeps them cheap to change together, while the rules below keep them apart enough to split
later:

- **One HTTP function per module**, which routes in-process; separate functions only for authorizers,
  event consumers and jobs
  ([ADR-017](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/decisions/ADR-017-function-granularity-and-cross-boundary-communication.md)).
- **Modules never import each other.** Each owns its tables; side effects between modules travel as
  events on the platform's bus.
- **Each module registers its own routes** on the web API that
  [`cdk-bff-subscriptions`](https://github.com/chocala-cloud/cdk-bff-subscriptions) owns, so the BFF
  never depends on this repository.
- **A person exists only when the human gives their data**; their `personId` is derived from their
  identity, so creating one is a single conditional write
  ([ADR-012](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/decisions/ADR-012-organizations-resolved-by-authorizers.md),
  [ADR-013](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/decisions/ADR-013-onboarding-user-driven-free-tier.md)).

## Architecture

[![cdk-modulith-core: the person module's stacks, its function on the BFF's web API and its table](.github/readme/architecture.drawio.svg)](.github/readme/architecture.drawio.svg)

The diagram shows what `main` deploys, read on 2026-12-06. Development and production are identical,
each in its own account.

- **`ModulithCorePerson`** holds the person module's function, on Python 3.14 and arm64, with X-Ray. It registers
  `POST /v1/people` and `GET /v1/people/me` on the BFF's web API, behind the session authorizer, from the
  IDs the BFF publishes in SSM Parameter Store.
- **`ModulithCorePersonData`** holds the `persons` table, on demand, with point-in-time recovery and
  retained if the stack is deleted.
- **`ModulithCoreCatalog`** holds the catalog module's function, on Python 3.14 and arm64, with X-Ray. It
  registers `GET /v1/organizations/categories`, `GET /v1/values` and `GET /v1/plans` on the BFF's web API,
  behind the session authorizer. Its content is constants in its code, so it has no data stack yet.
- **`ModulithCoreCloudWatch`** draws a dashboard of the modules' functions.
- **`GithubAccessModulithCore`** holds the roles GitHub Actions assumes through OIDC to diff and deploy.

Inside, each module is hexagonal: `domain` (model, ports and use cases, with no I/O), `adapter`
(inbound HTTP, outbound DynamoDB), `config` and `lambdas`, which wires them. The contracts in
[`.importlinter`](.importlinter) enforce it. The module's internals are described in the context
repository's
[`ARCHITECTURE.md`](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/repos/cdk-modulith-core/ARCHITECTURE.md),
and the whole system in its
[AWS architecture](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/infrastructure/aws-architecture.md).

## Costs

Measured in AWS Cost Explorer for November 2026, in US dollars, per environment:

| Service and resource                                 | Development | Production |
| ---------------------------------------------------- | ----------: | ---------: |
| Lambda: the person function, within the free tier    |       <0.01 |      <0.01 |
| DynamoDB: `persons`, on demand                       |       <0.01 |      <0.01 |
| **This repository**                                  |   **<0.01** |  **<0.01** |
| The whole account, every repository and tax included |        4.56 |       4.49 |

The split is by service, because the `Project` tag on every stack is not yet a cost allocation tag, so
Cost Explorer cannot group by repository. Every figure but the last row is before tax.

## Getting started

Prerequisites: [mise](https://mise.jdx.dev), which installs the versions pinned in
[`mise.toml`](mise.toml) (Python 3.14, uv, and Node 22 for the CDK CLI), and Docker or Podman for the
integration tests, which start DynamoDB Local and WireMock with testcontainers.

```bash
mise install
make install    # uv sync and the pre-commit hook
make check      # format, types, import contracts, complexity, tests with coverage, synth
```

Run `make install` from the main checkout rather than a worktree: the pre-commit hook is shared by every
worktree. `make check` needs no AWS access. Each module is a uv workspace member under
[`modules/`](modules); [`scripts/build_artifact.sh`](scripts/build_artifact.sh) (`make package`) builds
one Lambda artifact per module in `dist/<module>/`.

Commands verified on 2026-12-06.

## Deploy

GitHub Actions deploys the `ModulithCore*` stacks:

| When                               | Workflow                                         | What it does                                                                                      |
| ---------------------------------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------- |
| A pull request                     | [CI](.github/workflows/ci.yml)                   | The checks, every test layer and the artifact                                                     |
| A pull request                     | [CDK diff](.github/workflows/cdk-diff.yml)       | The development and production diffs, in the job summary                                          |
| A merge to `main`                  | [Deploy DEV](.github/workflows/deploy-dev.yml)   | Builds the artifacts, tests, deploys `ModulithCore*-development`                                  |
| A `v*.*.*` tag pushed by the owner | [Deploy PROD](.github/workflows/deploy-prod.yml) | Builds, tests, waits for the owner's approval, shows the diff, deploys `ModulithCore*-production` |

- **Credentials.** The workflows assume the roles in `GithubAccessModulithCore-<env-slug>` through
  GitHub OIDC; no AWS key is stored anywhere. The production deploy waits for the owner's approval in the
  GitHub environment `production`, and its role trusts only the owner's runs in that environment.
- **Destructive changes** (a replacement or a deletion) fail in CI on purpose
  (`--require-approval destructive`) and are deployed from a workstation with `make deploy-dev` or
  `make deploy-prod`, through the AWS SSO profiles `avila-labs-dev` and `avila-labs-prod`.
- **The access stacks** are deployed only from a workstation: `make deploy-github-stack-dev` and
  `make deploy-github-stack-prod`.
- **Order.** The BFF's web API must exist first: this repository reads its IDs at deploy time.

## Usage

The person module serves two routes, reached through the web app's `/api/*` proxy with the session
cookie, never directly:

- `POST /v1/people` creates the caller's person: `201` with the person. If the caller already has one,
  it returns the stored person, unchanged; an invalid body gets `400`.
- `GET /v1/people/me` returns it: `200` with the person, or `404` with `code: person_not_found` before
  onboarding.

The catalog module serves what the onboarding shows, each list as a bare JSON array of codes and English
names that the web translates by code:

- `GET /v1/organizations/categories`: the categories of group, each with its kinds.
- `GET /v1/values`: every value, with the categories, kinds and plans it can be assigned to.
- `GET /v1/plans`: the plans and their entitlements; today only `FREE`.

Other modules read the values a group starts with, and a plan's entitlements, through the catalog's
internal client, `CatalogInternalClient`.

The requests and responses are the functional tests' fixtures, in
[`tests/functional/fixtures/`](tests/functional/fixtures). To run the function with them on your
machine, against DynamoDB Local:

```bash
make test-func
```

## Tests

```bash
make test         # every layer
make coverage     # unit, infra and integration, with the 90% coverage floor
make test-pkg     # builds the artifact and checks it
make mutation     # mutation testing, slow
```

Five layers, each proving one thing:

| Layer                                     | Proves                                                                       |
| ----------------------------------------- | ---------------------------------------------------------------------------- |
| [`tests/unit/`](tests/unit)               | The use cases and the configuration, with no I/O (an import contract checks) |
| [`tests/integration/`](tests/integration) | Each adapter against DynamoDB Local and WireMock                             |
| [`tests/functional/`](tests/functional)   | The whole handler, from an API Gateway event to its response                 |
| [`tests/packaging/`](tests/packaging)     | The built artifact imports and runs                                          |
| [`tests/infra/`](tests/infra)             | Each stack's template: routes, authorizer, table, permissions                |

A new use case starts with its unit tests, gets an integration test for each adapter it adds, and a
functional fixture for each route.

## Security

- **No long-lived credentials.** CI uses GitHub OIDC roles; people use AWS SSO.
- **Least privilege.** The person function may only get and put items in `persons`; the catalog function
  has no data permission at all.
- **Every route has an authorizer.** The routes are registered behind the BFF's session authorizer; the
  function trusts the user context the authorizer builds, never the request body, for who is calling.
- **Reporting a vulnerability:** use this repository's Security tab, _Report a vulnerability_, rather
  than a public issue.

## Contributing

Contributions are by invitation, and issues are welcome. Branches, commits and pull requests follow the
conventions in the context repository's
[`CONTRIBUTING.md`](https://github.com/chocala-cloud/ai-product-engineering-context/blob/main/CONTRIBUTING.md).
`.orca/new-worktree.sh` creates a worktree for a new branch with that naming.

## Status

The person module is deployed in both environments; the organizations and catalog modules are built and
deploy to development from `main`. The subscriptions, billing and kudos modules are agreed and not built
yet; the target is told in the context repository. Work in progress is tracked in this repository's
[issues](https://github.com/chocala-cloud/cdk-modulith-core/issues).

## Licence

© 2026 Anderson Gonzalez. All rights reserved.
