from typing import Any

from aws_cdk import Stack, Tags
from aws_cdk.aws_iam import OidcProviderNative, OpenIdConnectPrincipal, PolicyDocument, PolicyStatement, Role
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class GithubAccessStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, *, environment_config: EnvironmentConfig, **kwargs: Any) -> None:
        super().__init__(scope, construct_id, **kwargs)
        github = environment_config.github

        # The repository puts immutable IDs in the subject: the plain
        # repo:chocala-cloud/cdk-modulith-core form never matches a token
        subject_prefix = "repo:chocala-cloud@328672814/cdk-modulith-core@1450447224"
        bootstrap_role_prefix = f"arn:aws:iam::{self.account}:role/cdk-hnb659fds"
        bootstrap_role_suffix = f"{self.account}-{self.region}"
        modulith_stacks_arn = f"arn:aws:cloudformation:{self.region}:{self.account}:stack/ModulithCore*-{environment_config.env_slug}/*"

        github_provider = OidcProviderNative.from_oidc_provider_arn(
            self,
            "GithubOidcProvider",
            f"arn:aws:iam::{self.account}:oidc-provider/token.actions.githubusercontent.com",
        )

        deploy_claims = {"token.actions.githubusercontent.com:aud": "sts.amazonaws.com"}
        if github.deploy_actor_id is not None:
            deploy_claims["token.actions.githubusercontent.com:actor_id"] = github.deploy_actor_id

        deploy_subjects = []
        if github.deploy_ref is not None:
            deploy_subjects.append(f"{subject_prefix}:ref:{github.deploy_ref}")
        if github.deploy_environment is not None:
            deploy_subjects.append(f"{subject_prefix}:environment:{github.deploy_environment}")
        # A single subject stays a string, as the deployed trust policies hold it
        trusted_subjects = deploy_subjects[0] if len(deploy_subjects) == 1 else deploy_subjects

        Role(
            self,
            "DeployRole",
            role_name="github-deploy-cdk-modulith-core",
            assumed_by=OpenIdConnectPrincipal(
                github_provider,
                conditions={
                    "StringEquals": deploy_claims,
                    "StringLike": {"token.actions.githubusercontent.com:sub": trusted_subjects},
                },
            ),
            inline_policies={
                "AssumeCdkBootstrapRoles": PolicyDocument(
                    statements=[
                        PolicyStatement(
                            actions=["sts:AssumeRole"],
                            resources=[
                                f"{bootstrap_role_prefix}-deploy-role-{bootstrap_role_suffix}",
                                f"{bootstrap_role_prefix}-file-publishing-role-{bootstrap_role_suffix}",
                                f"{bootstrap_role_prefix}-lookup-role-{bootstrap_role_suffix}",
                            ],
                        )
                    ]
                )
            },
        )

        Role(
            self,
            "DiffRole",
            role_name="github-diff-cdk-modulith-core",
            assumed_by=OpenIdConnectPrincipal(
                github_provider,
                conditions={
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                        "token.actions.githubusercontent.com:sub": f"{subject_prefix}:pull_request",
                    },
                },
            ),
            inline_policies={
                "ReadModulithStacks": PolicyDocument(
                    statements=[
                        PolicyStatement(
                            actions=["cloudformation:DescribeStacks", "cloudformation:GetTemplate"],
                            resources=[modulith_stacks_arn],
                        )
                    ]
                )
            },
        )

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "github-access")
