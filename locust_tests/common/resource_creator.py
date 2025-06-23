import logging
import mimetypes
import os
from typing import Type, TypeVar, Union

from utils.api_models.job_entity import Job

logger = logging.getLogger(__name__)
T = TypeVar("T")


class ResourceCreator:
    def __init__(self, client, headers):
        self.client = client
        self.headers = headers

    # ----- GENERIC FETCH -----
    def fetch(self, endpoint: str, model: Type[T]) -> list[T]:
        resp = self.client.get(endpoint, headers=self.headers)
        resp.raise_for_status()
        response_data = resp.json()
        print(response_data)
        if "data" in response_data:
            results = response_data["data"]
        else:
            results = response_data
        return [model(**item) for item in results]

    # ----- GENERIC CREATE -----
    def create(
        self, endpoint: str, data: dict, model: Type[T], files: dict = None
    ) -> T:
        if files:
            resp = self.client.post(
                endpoint, data=data, files=files, headers=self.headers
            )
        else:
            resp = self.client.post(endpoint, json=data, headers=self.headers)

        resp.raise_for_status()
        logger.info(
            f"Created resource type: {model.__name__} with id: {resp.json().get('id')}"
        )
        return model(**resp.json())

    def fetch_jobs(self) -> list[Job]:
        res = self.fetch("jobs", Job)
        return res

    def fetch_jobs_completed(self) -> list[Job]:
        res = self.fetch("jobs", Job)
        jobs = [r for r in res if r.status == "COMPLETED"]
        return jobs
