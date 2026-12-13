from dataclasses import replace

import pytest

from tests.support.factory.organizations import TEST_PERSON

pytestmark = pytest.mark.unit


def test_person_full_name_joins_the_first_and_last_name() -> None:
    assert TEST_PERSON.full_name == "Ana Ávila"


def test_person_full_name_of_a_person_without_last_name_is_the_first_name() -> None:
    assert replace(TEST_PERSON, last_name=None).full_name == "Ana"
