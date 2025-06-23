from locust import events

import logging

from locust_tests.common.conf import auth_token_user_nf
from locust_tests.common.resource_creator import ResourceCreator
from locust_tests.common.resource_deleter import ResourceDeleter
from utils.api_models.job_entity import Job

logger = logging.getLogger(__name__)


jobs: list[Job] = []
jobs_completed: list[Job] = []


@events.init.add_listener
def on_locust_init(environment, **kwargs):
    logger.info("🔧 Loading shared test data...")
    logger.info(f"Using host: {environment.parsed_options.host}")

    user_class = environment.runner.user_classes[0]
    user_class.host = environment.parsed_options.host
    headers = {"Authorization": f"Bearer {auth_token_user_nf()}"}
    temp_user = user_class(environment)
    client = temp_user.client
    creator = ResourceCreator(client, headers)

    global jobs
    jobs = creator.fetch_jobs()
    global jobs_completed
    jobs_completed = creator.fetch_jobs_completed()


@events.test_stop.add_listener
def cleanup_shared_data(environment, **kwargs):
    logger.info("Cleaning up shared test data...")
    user_class = environment.runner.user_classes[0]
    user_class.host = environment.parsed_options.host
    headers = {"Authorization": f"Bearer {auth_token_user_nf()}"}
    temp_user = user_class(environment)
    client = temp_user.client

    deleter = ResourceDeleter(client, headers)
