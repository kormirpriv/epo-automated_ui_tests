from locust.contrib.fasthttp import FastHttpSession


class APIClient:
    def __init__(self, client: FastHttpSession, token: str):
        self.client = client
        self.headers = {"Authorization": f"Bearer {token}"}

    def post(self, endpoint: str, files=None, data=None, json=None):
        return self.client.post(
            endpoint, headers=self.headers, files=files, data=data, json=json
        )

    def get(self, endpoint: str, params=None):
        return self.client.get(endpoint, headers=self.headers, params=params)

    def put(self, endpoint, data=None, json=None):
        return self.client.put(endpoint, headers=self.headers, data=data, json=json)

    def delete(self, endpoint: str):
        return self.client.delete(endpoint, headers=self.headers)

    def head(self, endpoint):
        return self.client.head(endpoint, headers=self.headers)

    def patch(self, endpoint, data=None, json=None):
        return self.client.patch(endpoint, headers=self.headers, data=data, json=json)
