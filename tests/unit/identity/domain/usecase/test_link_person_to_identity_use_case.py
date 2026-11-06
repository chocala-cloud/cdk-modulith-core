from dataclasses import replace

import pytest

from modulith_core.identity.domain.model.errors import IdentityAlreadyLinkedError, IdentityNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId, PersonId
from modulith_core.identity.domain.port.inbound.link_person_to_identity_port import LinkPersonToIdentityInputValue
from modulith_core.identity.domain.usecase.link_person_to_identity_use_case import LinkPersonToIdentityUseCase
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_PERSON_ID, create_identity
from tests.support.identity.stubs import IdentityRepositoryStub

pytestmark = pytest.mark.unit

_LINK = LinkPersonToIdentityInputValue(identity_id=TEST_IDENTITY_ID, person_id=TEST_PERSON_ID)


def test_link_stores_the_person_on_the_identity() -> None:
    identity = create_identity()
    repository = IdentityRepositoryStub(stored=[identity])

    linked = LinkPersonToIdentityUseCase(identity_repository=repository).handle(_LINK)

    assert repository.updated == [replace(identity, person_id=TEST_PERSON_ID)]
    assert linked.person_id == TEST_PERSON_ID


def test_link_of_the_same_person_again_changes_nothing() -> None:
    identity = create_identity(person_id=TEST_PERSON_ID)
    repository = IdentityRepositoryStub(stored=[identity])

    linked = LinkPersonToIdentityUseCase(identity_repository=repository).handle(_LINK)

    assert repository.updated == []
    assert linked == identity


def test_link_to_an_identity_of_another_person_fails() -> None:
    repository = IdentityRepositoryStub(stored=[create_identity(person_id=PersonId("01JC5Z8Y6QOTHERPERSONZZZZZ"))])

    with pytest.raises(IdentityAlreadyLinkedError, match=r"is linked to '01JC5Z8Y6QOTHERPERSONZZZZZ', not '01JC5Z8Y6QA1B2C3D4E5F6G7H8'$"):
        LinkPersonToIdentityUseCase(identity_repository=repository).handle(_LINK)

    assert repository.updated == []


def test_link_of_an_unknown_identity_fails() -> None:
    link = LinkPersonToIdentityInputValue(identity_id=IdentityId("01JC5Z8Y6QUNKNOWNUNKNOWNUNK"), person_id=TEST_PERSON_ID)

    with pytest.raises(IdentityNotFoundError, match=r"^no identity '01JC5Z8Y6QUNKNOWNUNKNOWNUNK'$"):
        LinkPersonToIdentityUseCase(identity_repository=IdentityRepositoryStub()).handle(link)
