from modulith_core.catalog.domain.model.category import Category, CategoryCode, Kind, KindCode
from modulith_core.catalog.domain.model.plan import Entitlements, Plan, PlanCode
from modulith_core.catalog.domain.model.value import Value

TEST_CATEGORY = Category(
    code=CategoryCode.SPORTS,
    name="Sports and esports",
    kinds=(Kind(code=KindCode.SPORTS_TEAM, name="Sports team or club"), Kind(code=KindCode.ESPORTS_TEAM, name="Esports team")),
)
TEST_CATEGORY_VALUE = Value(
    code="EFFORT",
    name="Effort",
    description="Gives everything in every practice and every game.",
    categories=(CategoryCode.SPORTS,),
    plans=(PlanCode.FREE,),
)
TEST_KIND_VALUE = Value(
    code="GOOD_AIM",
    name="Good aim",
    description="Lands the shot that decides the round.",
    kinds=(KindCode.ESPORTS_TEAM,),
    plans=(PlanCode.FREE,),
)
# Every number differs, so a field mapped to its neighbour shows in the output
TEST_ENTITLEMENTS = Entitlements(max_people=25, kudos_cap=20, max_values=8, team_values=True, max_teams=3, max_free_organizations=2)
TEST_PLAN = Plan(code=PlanCode.FREE, name="Free", entitlements=TEST_ENTITLEMENTS)
