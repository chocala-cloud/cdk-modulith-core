from pathlib import Path

from aws_cdk import App, Environment

from infra.config.environments import environments
from infra.stacks.cloudwatch_stack import CloudWatchStack
from infra.stacks.github_access_stack import GithubAccessStack
from infra.stacks.identity_data_stack import IdentityDataStack
from infra.stacks.identity_stack import IdentityStack
from infra.stacks.person_data_stack import PersonDataStack
from infra.stacks.person_stack import PersonStack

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
        identity_stack = IdentityStack(
            app,
            f"ModulithCoreIdentity-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=dist / "identity" / "package",
            identities_table=identity_data_stack.identities_table,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Identity Stack ({config.env})",
        )
        person_data_stack = PersonDataStack(
            app,
            f"ModulithCorePersonData-{config.env_slug}",
            environment_config=config,
            env=env,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Person Data Stack ({config.env})",
        )
        person_stack = PersonStack(
            app,
            f"ModulithCorePerson-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=dist / "person" / "package",
            persons_table=person_data_stack.persons_table,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Person Stack ({config.env})",
        )
        CloudWatchStack(
            app,
            f"ModulithCoreCloudWatch-{config.env_slug}",
            environment_config=config,
            env=env,
            functions=(*identity_stack.functions, *person_stack.functions),
            termination_protection=config.termination_protection,
            description=f"Modulith Core CloudWatch Stack ({config.env})",
        )
        # Outside the ModulithCore* selector: CI must never deploy the roles it runs as
        GithubAccessStack(
            app,
            f"GithubAccessModulithCore-{config.env_slug}",
            environment_config=config,
            env=env,
            termination_protection=config.termination_protection,
            description=f"GitHub access ({config.env}): Actions deploy and diff roles",
        )

    return app


if __name__ == "__main__":
    build_app().synth()
