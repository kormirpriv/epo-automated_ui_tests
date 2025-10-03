import requests


class APIClient:
    def __init__(self, base_url: str, token: str, request_app: str = None):
        self.base_url = base_url
        self.headers = {"Authorization": f"Bearer {token}"}
        if request_app:
            self.request_app = self.headers.update({"request_app": f"{request_app}"})
        self.verify = False

    def post(
        self,
        endpoint: str,
        files=None,
        data=None,
        json=None,
    ):
        url = f"{self.base_url}{endpoint}"
        response = requests.post(
            url,
            headers=self.headers,
            files=files,
            data=data,
            json=json,
            verify=self.verify,
        )
        return response

    def get(self, endpoint: str, params=None):
        url = f"{self.base_url}{endpoint}"
        response = requests.get(
            url, headers=self.headers, params=params, verify=self.verify
        )
        return response

    def put(self, endpoint, data=None, json=None):
        url = f"{self.base_url}{endpoint}"
        response = requests.put(
            url, headers=self.headers, data=data, json=json, verify=self.verify
        )
        return response

    def delete(self, endpoint: str):
        url = f"{self.base_url}{endpoint}"
        response = requests.delete(url, headers=self.headers, verify=self.verify)
        return response

    def head(self, next_url):
        response = requests.head(next_url, headers=self.headers, verify=self.verify)
        return response

    def patch(self, endpoint, data=None, json=None, params=None):
        url = f"{self.base_url}{endpoint}"
        response = requests.patch(
            url,
            headers=self.headers,
            data=data,
            json=json,
            params=params,
            verify=self.verify,
        )
        return response
