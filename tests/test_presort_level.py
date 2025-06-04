import io
import logging
import zipfile

import pandas as pd

from utils.report_parser import parse_summary_split, parse_raport
from utils.api_client import APIClient

logger = logging.getLogger(__name__)


def test_api_client(api_client: APIClient):
    response = api_client.get(
        endpoint="jobs?order_by=-start_date_time&page=1&page_size=10&search="
    )
    logging.info(response.text)
    print(response.text)


def test_report(api_client: APIClient, request):
    response = api_client.get(endpoint="jobs/1350/reports")
    assert response.status_code == 200
    request.node.response = response
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        for filename in z.namelist():
            with z.open(filename) as file:
                if "summary" in filename.lower() and "split" in filename.lower():
                    logger.info(f"Found summary {filename}")
                    df = pd.read_excel(file, sheet_name="Locations")
                    parse_summary_split(df)
                else:
                    logger.info(f"Found report {filename}")
                    df = pd.read_excel(file)
                    parse_raport(df)
