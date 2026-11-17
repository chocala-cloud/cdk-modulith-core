from typing import Any

from aws_cdk import Duration, Stack, Tags
from aws_cdk.aws_cloudwatch import Dashboard, GraphWidget, IWidget, PeriodOverride, TextWidget
from aws_cdk.aws_lambda import IFunction
from constructs import Construct

from infra.config.environment import EnvironmentConfig


class CloudWatchStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        environment_config: EnvironmentConfig,
        functions: tuple[IFunction, ...],
        **kwargs: Any,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        period = Duration.minutes(1)

        rows: list[list[IWidget]] = []
        for function in functions:
            rows.append([TextWidget(markdown=f"### {function.function_name}", width=24, height=1)])
            rows.append(
                [
                    GraphWidget(
                        title="Errors",
                        width=6,
                        height=6,
                        left=[function.metric_errors(statistic="Sum", period=period)],
                    ),
                    GraphWidget(
                        title="Duration",
                        width=6,
                        height=6,
                        left=[
                            function.metric_duration(statistic="Average", period=period, label="Average"),
                            function.metric_duration(statistic="p99", period=period, label="p99"),
                        ],
                    ),
                    GraphWidget(
                        title="Invocations",
                        width=6,
                        height=6,
                        left=[function.metric_invocations(statistic="Sum", period=period)],
                    ),
                    GraphWidget(
                        title="Concurrent executions",
                        width=6,
                        height=6,
                        left=[function.metric("ConcurrentExecutions", statistic="Maximum", period=period)],
                    ),
                ]
            )

        Dashboard(
            self,
            "LambdaDashboard",
            dashboard_name=f"modulith-core-{environment_config.env_slug}",
            period_override=PeriodOverride.AUTO,
            widgets=rows,
        )

        Tags.of(self).add("Project", "cdk-modulith-core")
        Tags.of(self).add("Environment", environment_config.env)
        Tags.of(self).add("ManagedBy", "cdk")
        Tags.of(self).add("Module", "observability")
