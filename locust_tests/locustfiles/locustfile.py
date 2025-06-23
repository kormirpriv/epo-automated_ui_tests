import logging
import time

from locust import events

from locust_tests.locustfiles.test_auth import AuthenticatedUser
from locust_tests.locustfiles.test_job import JobUser


@events.request.add_listener
def log_failure(
    request_type, name, response_time, response_length, exception, context, **kwargs
):
    if exception:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        logging.error(f"Error [{ts}] - {name}: {exception}")


users = [AuthenticatedUser, JobUser]
