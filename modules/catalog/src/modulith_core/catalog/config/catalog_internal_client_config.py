from modulith_core.catalog.adapter.inbound.internal.catalog_internal_client import CatalogInternalClient


def build_catalog_internal_client() -> CatalogInternalClient:
    from modulith_core.catalog.domain.usecase.get_plan_use_case import GetPlanUseCase
    from modulith_core.catalog.domain.usecase.list_assignable_values_use_case import ListAssignableValuesUseCase

    return CatalogInternalClient(list_assignable_values_port=ListAssignableValuesUseCase(), get_plan_port=GetPlanUseCase())
