import pytest

from modulith_core.catalog.domain.model.category import Category, CategoryCode, Kind, KindCode
from modulith_core.catalog.domain.usecase.list_categories_use_case import ListCategoriesUseCase

pytestmark = pytest.mark.unit


def test_list_categories_returns_the_four_categories_with_their_kinds_in_onboarding_order() -> None:
    categories = ListCategoriesUseCase().handle()

    assert categories == (
        Category(
            code=CategoryCode.WORK,
            name="Work",
            kinds=(Kind(code=KindCode.COMPANY, name="A company"), Kind(code=KindCode.COMPANY_TEAM, name="A team in a company")),
        ),
        Category(
            code=CategoryCode.SPORTS,
            name="Sports and esports",
            kinds=(Kind(code=KindCode.SPORTS_TEAM, name="Sports team or club"), Kind(code=KindCode.ESPORTS_TEAM, name="Esports team")),
        ),
        Category(
            code=CategoryCode.EDUCATION,
            name="Education",
            kinds=(Kind(code=KindCode.STUDENTS, name="Students"), Kind(code=KindCode.CLASS, name="A class or course")),
        ),
        Category(
            code=CategoryCode.COMMUNITY,
            name="Community and personal",
            kinds=(
                Kind(code=KindCode.VOLUNTEERS, name="Volunteers or non-profit"),
                Kind(code=KindCode.FRIENDS_FAMILY, name="Friends and family"),
                Kind(code=KindCode.OTHER, name="Something else"),
            ),
        ),
    )
