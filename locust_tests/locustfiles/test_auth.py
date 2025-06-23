from locust_tests.common.conf import configuration_nf


from locust import HttpUser, task, between

from urllib.parse import urlencode
import uuid


class AuthenticatedUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.configuration = configuration_nf()
        self.token = None

    def get_token(self):
        payload = {
            "username": self.configuration["token_auth"]["admin_username"],
            "password": self.configuration["token_auth"]["admin_password"],
            "grant_type": "password",
            "scope": self.configuration["token_auth"]["scope"],
            "client_id": self.configuration["token_auth"]["client_id"],
            "response_type": "token id_token",
            "nonce": str(uuid.uuid4()),
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
        }
        data = urlencode(payload)

        with self.client.post(
            url=self.configuration["token_auth"]["token_url"],
            data=data,
            headers=headers,
            name="Token Request",
            catch_response=True,
        ) as response:
            try:
                token = response.json().get("access_token")
                if not token:
                    response.failure("Token not found in response")
                    return None
                response.success()
                return token
            except Exception as e:
                response.failure(f"Token parsing failed: {str(e)}")
                return None

    @task
    def get_token_only(self):
        token = self.get_token()
        if token:
            self.token = token

    @task
    def access_protected_endpoint(self):
        self.token = self.get_token()
        if not self.token:
            return

        headers = {
            "Authorization": f"Bearer {self.token}",
        }

        with self.client.post(
            url=self.configuration["token_auth"]["user_manager_url"],
            headers=headers,
            name="User Manager Request",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Failed with {response.status_code}: {response.text}")
