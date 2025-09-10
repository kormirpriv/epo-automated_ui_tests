import json
import io
import logging
import os
import time
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from tests.conftest import mapping_file_factory
from utils.api_client import APIClient
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.report_parser import parse_summary_split, parse_report
from utils.sftp_client import SFTPClient
from utils.validator import (
    process_summary_file,
    process_report_file,
    process_lines_summary_file,
    process_summary_splits_file,
)
from utils.waiters import wait_for_completion

logger = logging.getLogger(__name__)


class TestJobOptimizationReport:

    with open(
        str(Path(__file__).parent.parent / "tests/data/test_cases_scheduled.json"),
        encoding="utf-8",
    ) as f:
        raw_data = json.load(f)
        test_cases = [
            (d["local_files"], d["bct_file_path"], d["results"], d["id"])
            for d in raw_data
        ]
        test_ids = [d["id"] for d in raw_data]

    @pytest.mark.parametrize(
        "local_files, bct_file_path, expected_results, test_id",
        test_cases,
        ids=test_ids,
    )
    def test_optimize_scheduled(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        bct_file_path: str,
        expected_results: dict,
        test_id: str,
        request,
        configuration: dict,
        mapping_file_factory,
    ):
        file_path = str(Path(__file__).parent.parent / bct_file_path)
        address_dir = str(
            Path(__file__).parent.parent / "tests/data/address_files/presort_level"
        )

        files = mapping_file_factory(local_files, extension=".dmt")
        FileUploader.process_files(
            sftp_client=sftp_client,
            dir=str(
                Path(__file__).resolve().parent.parent
                / "tests"
                / "data"
                / "generated_mapping_files"
            ),
            local_files=files,
        )

        uploaded_files = FileUploader.process_files(
            sftp_client=sftp_client,
            dir=str(
                Path(__file__).resolve().parent.parent
                / "tests"
                / "data"
                / "address_files"
                / "presort_level"
            ),
            local_files=local_files,
        )

        job_client.create_job(
            name=f"test_{test_id}", file_path=file_path, notes="automated_test"
        )
        job_client.set_job_attributes(job_client.pk)
        response = job_client.optimize_job(job_client.pk, "FULL")
        logging.info(response.json()["message"])
        assert (
            response.status_code == 200
        ), f"Unexpected status from {response.url} - {response.text}"
        status = wait_for_completion(
            job_client,
            timeout=configuration.get("postal_configuration").get("job_timeout"),
        )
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
                        errors.extend(
                            process_lines_summary_file(
                                file, expected_results["lines_summary"]
                            )
                        )
                        errors.extend(
                            process_summary_splits_file(
                                file, expected_results["summary_splits"]
                            )
                        )

                    else:
                        errors = process_report_file(file, expected_results[filename])
                    assert (
                        not errors
                    ), f"Mismatches found in report {filename}:\n" + "\n".join(errors)
