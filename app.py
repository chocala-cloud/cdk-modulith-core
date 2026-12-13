from pathlib import Path

from aws_cdk import App, Environment

from infra.config.environments import environments
from infra.stacks.catalog_stack import CatalogStack
from infra.stacks.cloudwatch_stack import CloudWatchStack
from infra.stacks.github_access_stack import GithubAccessStack
from infra.stacks.organizations_data_stack import OrganizationsDataStack
from infra.stacks.organizations_stack import OrganizationsStack
from infra.stacks.person_data_stack import PersonDataStack
from infra.stacks.person_stack import PersonStack

DIST = Path(__file__).resolve().parent / "dist"


def build_app(dist: Path = DIST) -> App:
    app = App()
    for config in environments.values():
        env = Environment(account=config.account, region=config.region)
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
        organizations_data_stack = OrganizationsDataStack(
            app,
            f"ModulithCoreOrganizationsData-{config.env_slug}",
            environment_config=config,
            env=env,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Organizations Data Stack ({config.env})",
        )
        organizations_stack = OrganizationsStack(
            app,
            f"ModulithCoreOrganizations-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=dist / "organizations" / "package",
            organizations_table=organizations_data_stack.organizations_table,
            organization_slugs_table=organizations_data_stack.organization_slugs_table,
            members_table=organizations_data_stack.members_table,
            subscriber_counters_table=organizations_data_stack.subscriber_counters_table,
            persons_table=person_data_stack.persons_table,
            termination_protection=config.termination_protection,
            description=f"Modulith Core Organizations Stack ({config.env})",
        )
        catalog_stack = CatalogStack(
            app,
            f"ModulithCoreCatalog-{config.env_slug}",
            environment_config=config,
            env=env,
            code_path=dist / "catalog" / "package",
            termination_protection=config.termination_protection,
            description=f"Modulith Core Catalog Stack ({config.env})",
        )
        CloudWatchStack(
            app,
            f"ModulithCoreCloudWatch-{config.env_slug}",
            environment_config=config,
            env=env,
            functions=person_stack.functions + organizations_stack.functions + catalog_stack.functions,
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
