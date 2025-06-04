import logging
import os
import time
from pathlib import Path

import pytest
from utils.api_client import APIClient
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.sftp_client import SFTPClient
from utils.waiters import wait_for_completion


class TestJobOptimizationReport:

    @pytest.mark.parametrize(
        "local_files, bct_file_path",
        [
            (
                [
                    "24MXD04_FISALAD1_17329_zip3_5prd.csv",
                    "24MXD04_LASCANR1_50774_36932_zip3_5prd.csv",
                    "24MXD04_TWC_36932_zip3_5prd.csv",
                ],
                "tests/data/bct_files/bct_zip3_5prd.xlsx",
            )
        ],
    )
    def test_optimize_schedule(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        bct_file_path: str,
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
