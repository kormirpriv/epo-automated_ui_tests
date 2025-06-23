import logging
import logging
import time

from locust import FastHttpUser, task, between, events
from locust.exception import RescheduleTask

import locust_tests.common.shared_test_data as shared_data
from locust_tests.common.api_client import APIClient
from locust_tests.common.conf import configuration_nf, auth_token_user_nf

logger = logging.getLogger(__name__)


@events.request.add_listener
def log_failure(
    request_type, name, response_time, response_length, exception, context, **kwargs
):
    if exception:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        logger.error(f"Error [{ts}] - {name}: {exception}")


class JobUser(FastHttpUser):
    wait_time = between(0.5, 1)
    connection_timeout = 60
    network_timeout = 180

    def __init__(self, environment):
        super().__init__(environment)
        self.auth_token_user = None
        self.configuration = None

    def on_start(self):
        self.configuration = configuration_nf()
        self.auth_token_user = auth_token_user_nf()
        self.client = APIClient(self.client, self.auth_token_user)
        self.client.insecure = True
        self.jobs = shared_data.jobs
        self.jobs_completed = shared_data.jobs_completed

    @task
    def test_jobs(self):
        endpoint = "/jobs"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_jobs_stats(self):
        endpoint = "/jobs/stats"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_job_detail(self):
        endpoint = f"/jobs/{self.jobs[0].pk}"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_job_address_files(self):
        endpoint = f"/jobs/{self.jobs[0].pk}/address-files"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_job_summary(self):
        endpoint = f"/jobs/{self.jobs[0].pk}/summary"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_job_reports(self):
        if not self.jobs_completed:
            raise RescheduleTask()
        endpoint = f"/jobs/{self.jobs_completed[0].pk}/reports"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"

    @task
    def test_job_hd_results(self):
        endpoint = f"/jobs/{self.jobs[0].pk}/hd-results"
        response = self.client.get(endpoint)
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"
