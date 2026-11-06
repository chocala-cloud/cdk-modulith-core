from pathlib import Path

from aws_cdk import App, Environment

from infra.config.environments import environments
from infra.stacks.identity_data_stack import IdentityDataStack
from infra.stacks.identity_stack import IdentityStack

DIST = Path(__file__).resolve().parent / "dist"


def build_app(dist: Path = DIST) -> App:
    app = App()
    for config in environments.values():
        env = Environment(account=config.account, region=config.region)
        identity_data_stack = IdentityDataStack(
            app,
            f"ModulithCoreIdentityData-{config.env_slug}",
            environment_config=config,
            env=env,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Identity Data Stack ({config.env})",
        )
        IdentityStack(
            app,
            f"ModulithCoreIdentity-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=dist / "identity" / "package",
            identities_table=identity_data_stack.identities_table,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Identity Stack ({config.env})",
        )

    return app


if __name__ == "__main__":
    build_app().synth()
