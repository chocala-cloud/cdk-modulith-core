from modulith_core.catalog.domain.model.category import Category, CategoryCode, Kind, KindCode
from modulith_core.catalog.domain.model.plan import Entitlements, Plan, PlanCode
from modulith_core.catalog.domain.model.value import Value

CATEGORIES: tuple[Category, ...] = (
    Category(
        code=CategoryCode.WORK,
        name="Work",
        kinds=(
            Kind(code=KindCode.COMPANY, name="A company"),
            Kind(code=KindCode.COMPANY_TEAM, name="A team in a company"),
        ),
    ),
    Category(
        code=CategoryCode.SPORTS,
        name="Sports and esports",
        kinds=(
            Kind(code=KindCode.SPORTS_TEAM, name="Sports team or club"),
            Kind(code=KindCode.ESPORTS_TEAM, name="Esports team"),
        ),
    ),
    Category(
        code=CategoryCode.EDUCATION,
        name="Education",
        kinds=(
            Kind(code=KindCode.STUDENTS, name="Students"),
            Kind(code=KindCode.CLASS, name="A class or course"),
        ),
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

# A group starts with every value it can be assigned: more than its plan's max_values fails the catalogue's unit test
VALUES: tuple[Value, ...] = (
    Value(
        code="OWNERSHIP",
        name="Ownership",
        description="Takes responsibility for the outcome and sees things through.",
        categories=(CategoryCode.WORK,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="CUSTOMER_FIRST",
        name="Customer first",
        description="Puts the customer's needs at the heart of every decision.",
        categories=(CategoryCode.WORK,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="TEAMWORK",
        name="Teamwork",
        description="Works with others towards a shared goal.",
        categories=(CategoryCode.WORK, CategoryCode.EDUCATION, CategoryCode.COMMUNITY),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="BOLD_IDEAS",
        name="Bold ideas",
        description="Proposes new ideas and dares to try them.",
        categories=(CategoryCode.WORK,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="INTEGRITY",
        name="Integrity",
        description="Acts honestly and does the right thing, even when no one is watching.",
        categories=(CategoryCode.WORK,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="EFFORT",
        name="Effort",
        description="Gives everything in every practice and every game.",
        categories=(CategoryCode.SPORTS,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="TEAM_PLAY",
        name="Team play",
        description="Plays for the team, not for the spotlight.",
        categories=(CategoryCode.SPORTS,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="GOOD_COMMS",
        name="Good comms",
        description="Keeps everyone in the loop with clear, timely calls.",
        categories=(CategoryCode.SPORTS,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="LEADERSHIP",
        name="Leadership",
        description="Lifts the team up and leads by example.",
        categories=(CategoryCode.SPORTS,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="CLUTCH_MOMENT",
        name="Clutch moment",
        description="Delivers when it matters most.",
        categories=(CategoryCode.SPORTS,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="HELPING_OUT",
        name="Helping out",
        description="Lends a hand to anyone who needs it.",
        categories=(CategoryCode.EDUCATION,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="CURIOSITY",
        name="Curiosity",
        description="Asks questions and explores beyond what is required.",
        categories=(CategoryCode.EDUCATION,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="PERSEVERANCE",
        name="Perseverance",
        description="Keeps going when things get hard.",
        categories=(CategoryCode.EDUCATION,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="GREAT_IDEA",
        name="Great idea",
        description="Comes up with an idea that moves everyone forward.",
        categories=(CategoryCode.EDUCATION,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="SHOWING_UP",
        name="Showing up",
        description="Is there when it counts, time after time.",
        categories=(CategoryCode.COMMUNITY,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="KINDNESS",
        name="Kindness",
        description="Treats others with warmth and care.",
        categories=(CategoryCode.COMMUNITY,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="INITIATIVE",
        name="Initiative",
        description="Steps forward to get things going without being asked.",
        categories=(CategoryCode.COMMUNITY,),
        plans=(PlanCode.FREE,),
    ),
    Value(
        code="GENEROSITY",
        name="Generosity",
        description="Gives time, help or resources freely.",
        categories=(CategoryCode.COMMUNITY,),
        plans=(PlanCode.FREE,),
    ),
)

PLANS: tuple[Plan, ...] = (
    Plan(
        code=PlanCode.FREE,
        name="Free",
        entitlements=Entitlements(max_people=5, kudos_cap=10, max_values=5, team_values=False, max_teams=1, max_free_organizations=1),
    ),
)


def find_category(code: str) -> Category | None:
    return next((category for category in CATEGORIES if category.code == code), None)


def find_plan(code: str) -> Plan | None:
    return next((plan for plan in PLANS if plan.code == code), None)
