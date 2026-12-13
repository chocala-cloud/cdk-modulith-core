---
paths:
  - "infra/stacks/**"
  - "app.py"
---

# CDK resources

- Each module has two stacks per environment: `ModulithCore<Module>Data-<env-slug>` holds its stateful
  resources (tables); `ModulithCore<Module>-<env-slug>` holds the rest (Lambdas, queues, rules, pipes,
  the SSM parameters of its functions). A failure in the second never touches the first. A module without
  tables (catalog) has only the second.
- `GithubAccessModulithCore-<env-slug>` holds the GitHub Actions OIDC roles (`Module`: `github-access`):
  outside the `ModulithCore*` selector so CI never deploys the roles it runs as; deployed locally with
  `make deploy-github-stack-*`.
- Tables are `TableV2`, on demand, with `RemovalPolicy.RETAIN`, deletion protection and point-in-time
  recovery in every environment.
- Every stack tags itself with `Project` (`cdk-modulith-core`), `Environment` (`environment_config.env`:
  `DEVELOPMENT|PRODUCTION`), `ManagedBy` (`cdk`) and `Module` (four `Tags.of(self).add(...)` lines).
- IAM statements are explicit `PolicyStatement`s on the exact ARNs. Never `table.grant*()`: it adds
  `index/*`. The only `*` allowed is on actions that take no resource: `dynamodb:ListStreams` and X-Ray's
  `xray:PutTraceSegments` and `xray:PutTelemetryRecords`.
- A role that a resource checks when it is created (a Pipe) carries its statements in `inline_policies`, never
  `add_to_policy`: that adds a separate `AWS::IAM::Policy` the resource does not wait for, and its creation fails.
- `function_name` is `modulith-core-<module>-<use-case>-<env-slug>` (no `-function` suffix: the limit is
  64 characters). Runtime `PYTHON_3_14`, `ARM_64`, `Tracing.ACTIVE`, JSON logs to the module's log group
  `/avila-labs/<env-slug>/modulith-core-<module>-lambda-log-group`.
