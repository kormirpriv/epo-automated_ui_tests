import logging
import random
import pytest

from pydantic import ValidationError
from utils.api_client import APIClient
from utils.api_models.users_model import Users, User

logger = logging.getLogger(__name__)


first_name = f"User_{random.randint(1000, 9999)}"
last_name = f"Test_api_{random.randint(1000, 9999)}"
email = f"test_api_user_{random.randint(1000, 9999)}@sq3-partners.com"


@pytest.fixture()
def api_client(configuration: dict, auth_token_admin: str) -> APIClient:
    return APIClient(
        base_url=configuration["api"]["user_management_url"],
        token=auth_token_admin,
        request_app="postal_optimization",
    )


@pytest.fixture
def create_user(api_client: APIClient):
    response = api_client.get("")
    response.raise_for_status()
    try:
        users = Users(**response.json())
    except ValidationError as e:
        logger.error(f"Unexpected response for get 'addresses/files/unused': {e}")
        raise AssertionError(e)

    tenant_uuid = next(
        (u.tenant_uuid for u in users.data if u.tenant_name == "SQ3"), None
    )

    payload = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone_number": "",
        "phone_ext": "",
        "roles": ["user"],
        "tenant_uuid": tenant_uuid,
    }

    response = api_client.post("", json=payload)
    if response.status_code != 201:
        raise AssertionError(
            f"Unexpected status code: {response.status_code}, text: {response.text}"
        )

    try:
        user = User(**response.json())
    except ValidationError as e:
        logger.error(f"Unexpected response for get 'addresses/files/unused': {e}")
        raise AssertionError(e)

    yield user

    response = api_client.delete(f"{user.id}")
    response.raise_for_status()
    logger.info(f"User with id {user.id} deleted")


class TestUsers:

    def test_get_users(
        self,
        api_client: APIClient,
    ):
        response = api_client.get("")
        logger.info(response.text)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}. Should be 200. {response.text}"
        try:
            users = Users(**response.json())
            assert users.data != []
        except ValidationError as e:
            logger.error(f"Unexpected response for users:{e}")
            raise ValidationError(e)

    def test_create_user(self, api_client: APIClient, create_user: User):
        assert create_user.first_name == first_name
        assert create_user.last_name == last_name
        assert create_user.email == email

    def test_search_users(self, api_client: APIClient, create_user: User):
        response = api_client.get("", params={"search": email})
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}. Should be 200. {response.text}"
        try:
            users = Users(**response.json())
        except ValidationError as e:
            logger.error(f"Unexpected response for users:{e}")
            raise ValidationError(e)

        assert users.data[0].first_name == first_name
        assert users.data[0].last_name == last_name
        assert users.data[0].email == email

    @pytest.mark.parametrize(
        "field, key",
        [
            ("first_name", lambda u: u.first_name),
            ("last_name", lambda u: u.last_name),
            ("email", lambda u: u.email),
            ("roles", lambda u: str(u.roles)),
            ("tenant_name", lambda u: u.tenant_name),
        ],
    )
    def test_sorting(self, api_client: APIClient, field: str, key: any):
        response = api_client.get("", params={"order_by": field})
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}. Should be 200. {response.text}"
        try:
            users = Users(**response.json())
        except ValidationError as e:
            logger.error(f"Unexpected response for users:{e}")
            raise ValidationError(e)
        assert users.data == sorted(
            users.data, key=key
        ), f"Wrong users sorting order by {field}"
