import pytest

from modulith_core.identity.domain.model.errors import IdentityAlreadyExistsError
from modulith_core.identity.domain.model.identity import UserId
from modulith_core.identity.domain.port.inbound.create_identity_port import CreateIdentityInputValue
from modulith_core.identity.domain.usecase.create_identity_use_case import CreateIdentityUseCase
from tests.support.factory.identity import create_identity, unsaved
from tests.support.identity.stubs import CREATED_IDENTITY_ID, IdentityRepositoryStub

pytestmark = pytest.mark.unit


def test_create_identity_hands_the_repository_an_active_identity_for_the_cognito_user() -> None:
    repository = IdentityRepositoryStub()

    identity = CreateIdentityUseCase(identity_repository=repository).handle(CreateIdentityInputValue(user_id=UserId("sub-ana"), username="ana"))

    assert repository.created == [unsaved(create_identity())]
    assert identity == create_identity(identity_id=CREATED_IDENTITY_ID)


def test_create_identity_of_a_user_with_an_identity_fails() -> None:
    repository = IdentityRepositoryStub(stored=[create_identity(user_id=UserId("sub-ana"))])

    with pytest.raises(IdentityAlreadyExistsError, match=r"^user 'sub-ana' already has an identity$"):
        CreateIdentityUseCase(identity_repository=repository).handle(CreateIdentityInputValue(user_id=UserId("sub-ana"), username="ana"))

    assert repository.created == []
