import uuid
from requests import RequestException
import requests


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
