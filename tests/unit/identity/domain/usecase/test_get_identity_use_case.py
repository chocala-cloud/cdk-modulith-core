import pytest

from modulith_core.identity.domain.model.errors import IdentityNotFoundError, UserNotFoundError
from modulith_core.identity.domain.model.identity import IdentityId
from modulith_core.identity.domain.port.inbound.get_identity_port import GetIdentityOutputValue
from modulith_core.identity.domain.usecase.get_identity_use_case import GetIdentityUseCase
from tests.support.factory.identity import TEST_IDENTITY_ID, TEST_PERSON_ID, create_identity
from tests.support.identity.stubs import IdentityRepositoryStub, UserDirectoryStub

pytestmark = pytest.mark.unit


def test_get_identity_returns_the_identity_with_its_cognito_email() -> None:
    repository = IdentityRepositoryStub(stored=[create_identity(username="ana", person_id=TEST_PERSON_ID)])
    use_case = GetIdentityUseCase(identity_repository=repository, user_directory=UserDirectoryStub(emails={"ana": "ana@avila-labs.dev"}))

    output = use_case.handle(TEST_IDENTITY_ID)

    assert output == GetIdentityOutputValue(identity_id=TEST_IDENTITY_ID, person_id=TEST_PERSON_ID, email="ana@avila-labs.dev")


def test_get_identity_of_an_unknown_identity_fails() -> None:
    use_case = GetIdentityUseCase(identity_repository=IdentityRepositoryStub(), user_directory=UserDirectoryStub())

    with pytest.raises(IdentityNotFoundError, match=r"^no identity '01JC5Z8Y6QUNKNOWNUNKNOWNUNK'$"):
        use_case.handle(IdentityId("01JC5Z8Y6QUNKNOWNUNKNOWNUNK"))


def test_get_identity_of_a_user_missing_in_cognito_fails() -> None:
    repository = IdentityRepositoryStub(stored=[create_identity(username="ana")])
    use_case = GetIdentityUseCase(identity_repository=repository, user_directory=UserDirectoryStub(emails={}))

    with pytest.raises(UserNotFoundError, match=r"^user 'ana' not found$"):
        use_case.handle(TEST_IDENTITY_ID)
