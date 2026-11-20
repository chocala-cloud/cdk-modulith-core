from pathlib import Path
from typing import Any

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk.aws_dynamodb import TableV2
from aws_cdk.aws_iam import PolicyStatement
from aws_cdk.aws_lambda import Architecture, Code, Function, LoggingFormat, Runtime
from aws_cdk.aws_logs import LogGroup, RetentionDays
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class IdentityStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        code_path: Path,
        identities_table: TableV2,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        user_pool_id = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/cognito/user-pool-id")
        user_pool_arn = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-platform-infra/cognito/user-pool-arn")
        identities_index_arn = f"{identities_table.table_arn}/index/byIdentityId"
        code = Code.from_asset(str(code_path))
        environment = {
            "IDENTITIES_TABLE_NAME": identities_table.table_name,
            "USER_POOL_ID": user_pool_id,
            "POWERTOOLS_SERVICE_NAME": "modulith-core-identity",
        }

        log_group = LogGroup(
            self,
            "IdentityLambdaLogGroup",
            log_group_name=f"/avila-labs/{slug}/modulith-core-identity-lambda-log-group",
            retention=RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        create_identity_function = Function(
            self,
            "CreateIdentityFunction",
            function_name=f"modulith-core-identity-create-identity-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.identity.lambdas.create_identity_function.handler",
            code=code,
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment=environment,
        )
        create_identity_function.add_to_role_policy(
            PolicyStatement(actions=["dynamodb:PutItem", "dynamodb:GetItem"], resources=[identities_table.table_arn])
        )

        get_identity_function = Function(
            self,
            "GetIdentityFunction",
            function_name=f"modulith-core-identity-get-identity-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.identity.lambdas.get_identity_function.handler",
            code=code,
            memory_size=1024,
            timeout=Duration.seconds(10),
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment=environment,
        )
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:Query"], resources=[identities_index_arn]))
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["dynamodb:GetItem"], resources=[identities_table.table_arn]))
        get_identity_function.add_to_role_policy(PolicyStatement(actions=["cognito-idp:AdminGetUser"], resources=[user_pool_arn]))

        StringParameter(
            self,
            "CreateIdentityFunctionArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/identity/create-identity-function-arn",
            string_value=create_identity_function.function_arn,
        )
        StringParameter(
            self,
            "GetIdentityFunctionArnParameter",
            parameter_name=f"/avila-labs/{slug}/cdk-modulith-core/identity/get-identity-function-arn",
            string_value=get_identity_function.function_arn,
        )

        self.functions: tuple[Function, ...] = (create_identity_function, get_identity_function)

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "identity")
