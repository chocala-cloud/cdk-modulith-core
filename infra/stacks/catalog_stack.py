from pathlib import Path
from typing import Any

from aws_cdk import Duration, RemovalPolicy, Stack, Tags
from aws_cdk.aws_apigatewayv2 import HttpApi, HttpAuthorizer, HttpMethod, HttpRouteKey
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
from aws_cdk.aws_lambda import Architecture, Code, Function, LoggingFormat, Runtime, Tracing
from aws_cdk.aws_logs import LogGroup, RetentionDays
from aws_cdk.aws_ssm import StringParameter
from constructs import Construct

from infra.config.environment import EnvironmentConfig
from infra.web_api_route import WebApiRoute


class CatalogStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        code_path: Path,
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        slug = environment_config.env_slug

        log_group = LogGroup(
            self,
            "CatalogLambdaLogGroup",
            log_group_name=f"/avila-labs/{slug}/modulith-core-catalog-lambda-log-group",
            retention=RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        catalog_function = Function(
            self,
            "CatalogHttpFunction",
            function_name=f"modulith-core-catalog-http-{slug}",
            runtime=Runtime.PYTHON_3_14,
            architecture=Architecture.ARM_64,
            handler="modulith_core.catalog.lambdas.http_function.handler",
            code=Code.from_asset(str(code_path)),
            memory_size=1024,
            timeout=Duration.seconds(10),
            tracing=Tracing.ACTIVE,
            logging_format=LoggingFormat.JSON,
            log_group=log_group,
            environment={"POWERTOOLS_SERVICE_NAME": "modulith-core-catalog"},
        )

        self._add_web_api_routes(environment_config, catalog_function)

        self.functions: tuple[Function, ...] = (catalog_function,)

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "catalog")

    def _add_web_api_routes(self, environment_config: EnvironmentConfig, catalog_function: Function) -> None:
        slug = environment_config.env_slug
        api_id = StringParameter.value_for_string_parameter(self, f"/avila-labs/{slug}/cdk-bff-subscriptions/web-api/api-id")
        session_authorizer_id = StringParameter.value_for_string_parameter(
            self, f"/avila-labs/{slug}/cdk-bff-subscriptions/web-api/session-authorizer-id"
        )
        web_api = HttpApi.from_http_api_attributes(self, "WebApi", http_api_id=api_id)
        session_authorizer = HttpAuthorizer.from_http_authorizer_attributes(
            self, "SessionAuthorizer", authorizer_id=session_authorizer_id, authorizer_type="CUSTOM"
        )

        WebApiRoute(
            self,
            "ListCategoriesRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/organizations/categories", HttpMethod.GET),
            integration=HttpLambdaIntegration("ListCategoriesIntegration", catalog_function),
            authorizer=session_authorizer,
        )

        WebApiRoute(
            self,
            "ListValuesRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/values", HttpMethod.GET),
            integration=HttpLambdaIntegration("ListValuesIntegration", catalog_function),
            authorizer=session_authorizer,
        )

        WebApiRoute(
            self,
            "ListPlansRoute",
            http_api=web_api,
            route_key=HttpRouteKey.with_("/v1/plans", HttpMethod.GET),
            integration=HttpLambdaIntegration("ListPlansIntegration", catalog_function),
            authorizer=session_authorizer,
        )
