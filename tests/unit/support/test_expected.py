import pytest

from tests.support.expected import TIMESTAMP_PLACEHOLDER, ULID_PLACEHOLDER, assert_matches

pytestmark = pytest.mark.unit


def test_assert_matches_accepts_equal_values() -> None:
    assert_matches({"items": [1, {"name": None}]}, {"items": [1, {"name": None}]})


def test_assert_matches_accepts_a_ulid_for_the_ulid_placeholder() -> None:
    assert_matches({"identityId": "01JC5Z8Y6Q7K3M2N1P0R9S8T7V"}, {"identityId": ULID_PLACEHOLDER})


def test_assert_matches_refuses_a_value_that_is_not_a_ulid() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.identityId: 'not-a-ulid' is not a ULID$"):
        assert_matches({"identityId": "not-a-ulid"}, {"identityId": ULID_PLACEHOLDER})


def test_assert_matches_accepts_a_timestamp_with_milliseconds_and_z() -> None:
    assert_matches({"createdAt": "2026-11-07T10:00:00.000Z"}, {"createdAt": TIMESTAMP_PLACEHOLDER})


def test_assert_matches_refuses_a_timestamp_without_milliseconds() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.createdAt: '2026-11-07T10:00:00Z' is not a timestamp$"):
        assert_matches({"createdAt": "2026-11-07T10:00:00Z"}, {"createdAt": TIMESTAMP_PLACEHOLDER})


def test_assert_matches_refuses_an_extra_key() -> None:
    with pytest.raises(AssertionError, match=r"^\$: keys \['a', 'b'\] != \['a'\]$"):
        assert_matches({"a": 1, "b": 2}, {"a": 1})


def test_assert_matches_refuses_a_missing_key() -> None:
    with pytest.raises(AssertionError, match=r"^\$: keys \['a'\] != \['a', 'b'\]$"):
        assert_matches({"a": 1}, {"a": 1, "b": 2})


def test_assert_matches_refuses_lists_of_different_length() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.items: length 1 != 2$"):
        assert_matches({"items": [1]}, {"items": [1, 2]})


def test_assert_matches_refuses_a_placeholder_in_the_actual_value() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.identityId: '<ulid>' is not a ULID$"):
        assert_matches({"identityId": ULID_PLACEHOLDER}, {"identityId": ULID_PLACEHOLDER})


def test_assert_matches_refuses_a_bool_for_a_number() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.count: expected 1, got True$"):
        assert_matches({"count": True}, {"count": 1})


def test_assert_matches_names_the_path_that_differs() -> None:
    with pytest.raises(AssertionError, match=r"^\$\.body\.items\[1\]: expected 'b', got 'c'$"):
        assert_matches({"body": {"items": ["a", "c"]}}, {"body": {"items": ["a", "b"]}})
