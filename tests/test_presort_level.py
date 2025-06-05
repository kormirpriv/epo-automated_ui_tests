import io
import logging
import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import pytest
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.report_parser import parse_summary_split, parse_report
from utils.sftp_client import SFTPClient
from utils.validator import (
    compare_nested_dicts,
    process_summary_file,
    process_report_file,
)
from utils.waiters import wait_for_completion

logger = logging.getLogger(__name__)


class TestJobOptimizationReport:

    @pytest.mark.parametrize(
        "local_files, bct_file_path, expected_results",
        [
            (
                [
                    "24MXD04_FISALAD1_17329_zip3_5prd.csv",
                    "24MXD04_LASCANR1_50774_36932_zip3_5prd.csv",
                    "24MXD04_TWC_36932_zip3_5prd.csv",
                ],
                "tests/data/bct_files/bct_zip3_5prd.xlsx",
                {
                    "17329-FISH ALASKA.xlsx": {
                        "sortation": {"mxd": {"before_non_hd": 1, "after_non_hd": 1}}
                    },
                    "36932-Twice.xlsx": {
                        "sortation": {"mxd": {"before_non_hd": 5, "after_non_hd": 5}}
                    },
                    "50774-LASCANA.xlsx": {
                        "sortation": {"mxd": {"before_non_hd": 1, "after_non_hd": 1}}
                    },
                    "summary": "Summary Split - test_zip3_5prd.xlsx",
                    "locations": {
                        "24MXD04_FISALAD1_17329_zip3_5prd.csv": {"MXD": 1},
                        "24MXD04_LASCANR1_50774_36932_zip3_5prd.csv": {"MXD": 1},
                        "24MXD04_TWC_36932_zip3_5prd.csv": {"MXD": 5},
                    },
                },
            )
        ],
    )
    def test_optimize_schedule(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        bct_file_path: str,
        expected_results: dict,
        request,
    ):
        file_path = str(Path(__file__).parent.parent / bct_file_path)
        uploaded_files = FileUploader.process_files(
            sftp_client=sftp_client, local_files=local_files
        )
        job_client.create_job(
            name="test_zip3_5prd", file_path=file_path, notes="automated_test"
        )
        job_client.set_job_attributes(job_client.pk)
        response = job_client.optimize_job(job_client.pk, "FULL")
        logging.info(response.json()["message"])
        assert (
            response.status_code == 200
        ), f"Unexpected status from {response.url} - {response.text}"
        status = wait_for_completion(job_client)
        assert status == "COMPLETED", f" Unexpected status for job: {job_client.pk}"
        response = job_client.get_reports(job_client.pk)
        assert (
            response.status_code == 200
        ), f"Unexpected status from {response.url} - {response.text}"
        request.node.response = response
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            assert z.namelist(), f"Empty zip directory"
            for filename in z.namelist():
                with z.open(filename) as file:
                    assert file.read(), f"File {filename} from {response.url} is empty."
                    if expected_results["summary"] in filename:
                        errors = process_summary_file(
                            file, expected_results["locations"]
                        )
                    else:
                        errors = process_report_file(file, expected_results[filename])
                    assert (
                        not errors
                    ), f"Mismatches found in report {filename}:\n" + "\n".join(errors)
