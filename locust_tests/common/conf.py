import logging
import os
import uuid
from logging import getLogger

import requests
import yaml
from requests import RequestException

logger = getLogger(__name__)

with open(
    os.path.join(
        os.path.realpath(os.path.join(os.getcwd(), os.path.dirname(__file__))),
        "../../logging.yml",
    ),
    "r",
) as f:
    config = yaml.safe_load(f.read())
    logging.config.dictConfig(config)


def configuration_nf() -> dict:
    with open(os.path.join("env", "config.yaml"), "r", encoding="utf-8") as file:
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


def auth_token_admin_nf(configuration: dict = None) -> str:
    configuration = configuration_nf() if not configuration else configuration
    return auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )


def auth_token_user_nf(configuration: dict = None) -> str:
    configuration = configuration_nf() if not configuration else configuration
    return auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )
