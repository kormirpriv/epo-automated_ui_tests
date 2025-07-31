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
from utils.load_test_cases import load_raw_test_cases, generate_test_case_files
from utils.report_parser import parse_summary_split, parse_report
from utils.sftp_client import SFTPClient
from utils.validator import (
    compare_nested_dicts,
    process_summary_file,
    process_report_file,
)
from utils.waiters import wait_for_completion

logger = logging.getLogger(__name__)


class TestPalletLevel:

    BASE_DIR = Path(__file__).parent.parent
    TEST_CASES_PATH = BASE_DIR / "tests/data/test_cases_pallet_level.json"
    ADDRESS_TEMPLATE = BASE_DIR / "tests/data/templates/address_template.csv"
    BCT_TEMPLATE = BASE_DIR / "tests/data/templates/bct_template.xlsx"
    OUTPUT_DIR = BASE_DIR / "tests/data/address_files/generated"

    raw_data = load_raw_test_cases(TEST_CASES_PATH)
    test_cases, test_ids = generate_test_case_files(
        raw_data=raw_data,
        address_template=ADDRESS_TEMPLATE,
        bct_template=BCT_TEMPLATE,
        output_dir=OUTPUT_DIR,
    )

    @pytest.mark.parametrize(
        "local_files, bct_file_path, expected_results, test_id, dir",
        test_cases,
        ids=test_ids,
    )
    def test_pallet_level(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        bct_file_path: str,
        expected_results: dict,
        test_id: str,
        request,
        dir: str,
        mapping_file_factory,
    ):

        file_path = str(Path(__file__).parent.parent / bct_file_path)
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
            dir=dir,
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
                    if "Summary Split" not in filename:
                        errors = process_report_file(file, expected_results[filename])
                        assert (
                            not errors
                        ), f"Mismatches found in report {filename}:\n" + "\n".join(
                            errors
                        )
                    else:
                        logging.info(f"Skipping validation {filename}...")
