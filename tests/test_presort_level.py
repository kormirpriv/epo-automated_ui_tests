import logging

from utils.api_client import APIClient


def test_api_client(api_client: APIClient):
    response = api_client.get(endpoint="jobs?order_by=-start_date_time&page=1&page_size=10&search=")
    logging.info(response.text)
    print(response.text)