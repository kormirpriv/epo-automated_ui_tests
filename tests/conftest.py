import logging
from logging import config, getLogger

import os
import uuid
from pathlib import Path
from typing import Generator

import pytest
import requests
import yaml
from requests import RequestException
import zipfile
import io
from pathlib import Path
import datetime

from utils.api_client import APIClient
from utils.job_client import JobClient
from utils.report_saver import save_reports
from utils.sftp_client import SFTPClient

logger = getLogger(__name__)

with open(
    os.path.join(
        os.path.realpath(os.path.join(os.getcwd(), os.path.dirname(__file__))),
        "../logging.yml",
    ),
    "r",
) as f:
    config = yaml.safe_load(f.read())
    logging.config.dictConfig(config)


@pytest.fixture(scope="session")
def configuration() -> dict:
    repo_root = Path(__file__).resolve().parent.parent
    config_path = repo_root / "env" / "config.yaml"
    with config_path.open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def auth_token(configuration: dict, user: str, pswd: str) -> str:
    location = configuration.get("token_auth").get("token_url")
    payload = {
        "username": user,
        "password": pswd,
        "grant_type": "password",
        "scope": configuration.get("token_auth").get("scope"),
        "client_id": configuration.get("token_auth").get("client_id"),
        "response_type": "token id_token",
        "nonce": uuid.uuid4(),
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
    }

    try:
        response = requests.post(location, data=payload, headers=headers, verify=False)
        response.raise_for_status()
        token = response.json().get("access_token")
        if not token:
            raise ValueError("Token not found in response")

        headers = {
            "authorization": f"Bearer {token}",
        }
        location = configuration.get("token_auth").get("user_manager_url")
        response = requests.post(location, headers=headers, verify=False)
        response.raise_for_status()
        return token
    except RequestException as e:
        raise RequestException(e)
    except ValueError as e:
        raise ValueError(e)


@pytest.fixture()
def auth_token_admin(configuration: dict) -> str:
    return auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )


@pytest.fixture
def api_client(configuration: dict, auth_token_admin: str) -> APIClient:
    return APIClient(base_url=configuration["api"]["url"], token=auth_token_admin)


def pytest_runtest_makereport(item, call):
    if call.when == "call":
        if call.excinfo is not None:
            response = getattr(item, "response", None) or getattr(
                item._request.node, "response", None
            )
            if response:
                test_name = item.name
                save_reports(response, test_name)


@pytest.fixture()
def job_client(api_client: APIClient) -> JobClient:
    return JobClient(api_client=api_client)


@pytest.fixture()
def sftp_client(configuration: dict) -> Generator[SFTPClient, None, None]:
    sftp_conn = SFTPClient(
        configuration["sftp"]["host"],
        configuration["sftp"]["user"],
        configuration["sftp"]["password"],
    )
    sftp_conn.connect()
    yield sftp_conn
    sftp_conn.close_connection()


@pytest.fixture(scope="function")
def configure_postage(api_client: APIClient, configuration: dict):
    response = api_client.get("postage/postage-effective-dates")
    response.raise_for_status()
    initial_postage_pk = response.json()[0]["pk"]
    test_postage_pk = configuration.get("postal_configuration").get("postage_pk")
    response = api_client.patch(
        f"postage/postage-effective-dates",
        params={"postage_effective_date_pk": test_postage_pk},
    )
    response.raise_for_status()
    yield
    response = api_client.patch(
        f"postage/postage-effective-dates",
        params={"postage_effective_date_pk": initial_postage_pk},
    )
    response.raise_for_status()


