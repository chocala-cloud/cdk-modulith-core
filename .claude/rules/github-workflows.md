---
paths:
  - ".github/**"
---

# GitHub workflows

- AWS only through the roles of `GithubAccessModulithCore-<env-slug>`, assumed with
  `aws-actions/configure-aws-credentials` and the role ARN written literally. Never access keys or
  secrets.
- Never put `environment:` on a job: GitHub replaces `ref:…` with `environment:…` in the OIDC subject
  and no role trusts it. The gates are the roles' trust policies: dev deploys from `main`, prod from a
  `v*.*.*` tag pushed by the owner, pull requests only read templates.
- Least privilege: at most `contents: read` at workflow level; `id-token: write` only on the job that
  assumes a role.
- Every `uses:` pinned to a full commit SHA with the version as a comment
  (`actions/checkout@<sha> # v7.0.1`); Dependabot proposes the bumps. `actions/checkout` sets
  `persist-credentials: false`. The binfmt image of `docker/setup-qemu-action` is pinned by digest.
- CI deploys with `--require-approval destructive`: a replacement or deletion fails the run, and the
  owner deploys it locally.
- No caches on a job that assumes a role (setup-uv `enable-cache: false`, setup-node
  `package-manager-cache: false`, setup-qemu `cache-image: false`): zizmor reports cache poisoning on
  tag-triggered deploys.
- `set -o pipefail` before piping a command into `tee`, so a failed `cdk diff` fails the step.
- `scripts/build_artifact.sh` runs before any synth, diff or deploy (`cdk-synth.md`). A job that runs the
  packaging tests sets `PACKAGING_REQUIRE: "1"` and sets up QEMU for `linux/arm64`.
- A job that assumes a role never starts a container: the tests (DynamoDB Local, WireMock, the Lambda
  image, Ryuk with the Docker socket) run in a `test` job without `id-token`, which the deploy job `needs`.
- Workflows select only `ModulithCore*-<env-slug>`; the access stack stays outside that selector.
- actionlint and zizmor run through pre-commit (locally and in CI): fix their findings, never ignore
  one without a one-line reason.
