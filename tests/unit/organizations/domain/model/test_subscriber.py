import pytest

from modulith_core.organizations.domain.model.subscriber import to_individual_subscriber_id
from tests.support.factory.organizations import TEST_PERSON_ID

pytestmark = pytest.mark.unit


def test_to_individual_subscriber_id_is_the_persons_id() -> None:
    assert to_individual_subscriber_id(TEST_PERSON_ID) == "01JC5Z8Y6QXD2PHWEXH1FBKA6G"
