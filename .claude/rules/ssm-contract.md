---
paths:
  - "infra/stacks/**"
  - "tests/infra/stacks/**"
---

# Cross-repo contract

- SSM paths are written inline where the parameter is created:
  `f"/avila-labs/{environment_config.env_slug}/cdk-modulith-core/<module>/<name>"` — the producer is this
  repo, the area is the module.
- Every published path is pinned by an exact-equality assertion in its stack's test, and every path the
  stack reads by an exact set of the stack's SSM parameter defaults.
- Never rename or remove a published parameter without updating its consumers first.
- No CloudFormation exports (`CfnOutput(export_name=...)`) for values other repos consume.

| Direction | Path                                                                                  | Consumer / producer            |
| --------- | ------------------------------------------------------------------------------------- | ------------------------------ |
| reads     | `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/api-id`                         | cdk-bff-subscriptions          |
| reads     | `/avila-labs/<env-slug>/cdk-bff-subscriptions/web-api/session-authorizer-id`          | cdk-bff-subscriptions          |
| reads     | `/avila-labs/<env-slug>/cdk-platform-infra/events/bus-arn`                            | cdk-platform-infra             |
| publishes | `/avila-labs/<env-slug>/cdk-modulith-core/organizations/organization-slugs-table-arn` | cdk-bff-subscriptions (AVL-18) |
| publishes | `/avila-labs/<env-slug>/cdk-modulith-core/organizations/members-table-arn`            | cdk-bff-subscriptions (AVL-18) |
| publishes | `/avila-labs/<env-slug>/cdk-modulith-core/organizations/organizations-table-arn`      | cdk-bff-subscriptions (AVL-18) |
