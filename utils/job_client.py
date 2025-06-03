from utils.api_client import APIClient


class JobClient:
    def __init__(self, api_client: APIClient):
        self.api = api_client

    def create_job(self, name: str, file_path: str, notes: str = "") -> dict:
        with open(file_path, "rb") as f:
            files = {
                "file": (file_path.split("/")[-1], f),
            }
            data = {
                "name": name,
                "notes": notes,
            }
            response = self.api.post("/jobs", files=files, data=data)
            return response

    def get_job(self, job_id: str) -> dict:
        response = self.api.get(f"/jobs/{job_id}")
        response.raise_for_status()
        data = response.json()
        return data

    def set_job_attributes(self, job_id: str, attributes: list[dict]) -> dict:
        endpoint = f"/jobs/{job_id}/versions-metadata/set-attrs"
        response = self.api.post(endpoint, json=attributes)
        response.raise_for_status()
        return response.json()

    def optimize_job(self, job_id: str, optimization_type: str) -> dict:
        payload = {"optimization_type": optimization_type}
        return self.api.post(f"/jobs/{job_id}/schedule-optimization-job", json=payload)
