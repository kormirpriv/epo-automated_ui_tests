import contextlib
import io
import json
import logging
import time
import zipfile
from pathlib import Path

import pytest

from tests.conftest import mapping_file_factory
from utils.file_generators import generate_append_version_excel, random_prefix
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.line_configuration import config_lines
from utils.output_file_parser import get_column_imb_seq_from_sftp_csv
from utils.sftp_client import SFTPClient
from utils.validator import (
    process_summary_file,
    process_report_file,
)
from utils.waiters import wait_for_completion

logger = logging.getLogger(__name__)


def load_test_cases(path: Path) -> tuple[list[tuple], list[str]]:
    with open(path, encoding="utf-8") as f:
        raw_data = json.load(f)
    test_cases = [
        (
            d["local_files"],
            d["bct_file_path"],
            d.get("line_config", []),
            d.get("attributes", {}),
            d["results"],
            d["id"],
        )
        for d in raw_data
    ]
    test_ids = [d["id"] for d in raw_data]
    return test_cases, test_ids


class TestJobOptimizationImbSeq:

    test_cases, test_ids = load_test_cases(
        Path(__file__).parent.parent / "tests/data/test_cases_imb_seq.json"
    )

    @pytest.mark.parametrize(
        "local_files, bct_file_path, line_config, attributes, expected_results, test_id",
        test_cases,
        ids=test_ids,
    )
    def test_imq_seq(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        bct_file_path: str,
        line_config: list[str],
        attributes: dict,
        expected_results: dict,
        test_id: str,
        request,
        configuration: dict,
        append_file_factory,
        mapping_file_factory,
    ):
        IMB_SEQ_START = 100
        test_id = f"test_{test_id}_{random_prefix()}"
        logger.info(f"Running test: {test_id}")

        with config_lines(configuration, config_dict=line_config):
            # Prepare files
            file_path = Path(__file__).parent.parent / bct_file_path
            append_file_path = append_file_factory("AMR001", IMB_SEQ_START)
            address_dir = str(
                Path(__file__).parent.parent / "tests/data/address_files/imb_seq"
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
                    / "imb_seq"
                ),
                local_files=local_files,
            )

            FileUploader.process_files(
                sftp_client,
                dir=append_file_path.parent,
                base_path_sftp="./Add-A-Name",
                local_files=[append_file_path.name],
            )

            # Create and configure job
            job_client.create_job(
                name=f"test_{test_id}", file_path=str(file_path), notes="automated_test"
            )
            job_client.set_job_attributes(
                job_client.pk, add_a_name_amount=0, scheduled=False
            )

            # Optimize job
            response = job_client.optimize_job(job_client.pk, optimization_type="FULL")
            assert (
                response.status_code == 200
            ), f"Unexpected status from {response.url} - {response.text}"
            logger.info(f"Optimization response: {response.json()['message']}")

            # Wait for job to complete
            status = wait_for_completion(
                job_client, timeout=configuration["postal_configuration"]["job_timeout"]
            )
            assert status in [
                "HD COMPLETED",
                "COMPLETED",
            ], f"Unexpected status for job: {job_client.pk}"

            # Validate reports
            response = job_client.get_reports(job_client.pk)
            assert (
                response.status_code == 200
            ), f"Unexpected status from {response.url} - {response.text}"

            # Validate IMB SEQ output
            imb_seqs = get_column_imb_seq_from_sftp_csv(sftp_client, test_id)
            assert imb_seqs, f"No IMB SEQ values found in output for test_id={test_id}"
            assert imb_seqs == sorted(
                imb_seqs
            ), "imb_seqs is not sorted in ascending order"
            assert (
                imb_seqs[0].isdigit() and int(imb_seqs[0]) == IMB_SEQ_START
            ), f"imb_seqs does not start with {IMB_SEQ_START}, starts with {imb_seqs[0]}"
            assert all(
                seq.isdigit() for seq in imb_seqs
            ), "imb_seq values must be numeric"
            assert len(set(imb_seqs)) == len(imb_seqs), "imb_seq values are not unique"

    def test_imq_seq_wrong_version_id(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        configuration: dict,
        append_file_factory,
        mapping_file_factory,
    ):
        IMB_SEQ_START = 100
        test_id = "imb_seq_wrong_version_id"
        logger.info(f"Running test: {test_id}")
        line_config = {
            "name": "York_HD",
            "zip_ranges": [{"start": "00000", "end": "99999"}],
            "line_configs": [
                {
                    "pockets": 3,
                    "min_quantity_per_line": 1,
                    "max_quantity_all_lines": 200000,
                    "grouped_lines": 2,
                    "is_hd_only": False,
                    "solvent_ink": False,
                }
            ],
        }
        with config_lines(configuration, config_dict=[line_config]):
            # Prepare files
            file_path = (
                Path(__file__).parent.parent
                / "tests/data/bct_files/imb_seq/bct_220_scf.xlsx"
            )
            append_file_path = append_file_factory("wrong_id", IMB_SEQ_START)

            files = mapping_file_factory(
                ["24MXD04_AMELEGR1_60369_zip5_all.csv"], extension=".dmt"
            )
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
                    / "imb_seq"
                ),
                local_files=["24MXD04_AMELEGR1_60369_zip5_all.csv"],
            )

            FileUploader.process_files(
                sftp_client,
                dir=append_file_path.parent,
                base_path_sftp="./Add-A-Name",
                local_files=[append_file_path.name],
            )

            # Create and configure job
            job_client.create_job(
                name=f"test_{test_id}", file_path=str(file_path), notes="automated_test"
            )
            job_client.set_job_attributes(
                job_client.pk, add_a_name_amount=0, scheduled=False
            )

            # Optimize job
            response = job_client.optimize_job(job_client.pk, optimization_type="FULL")
            assert (
                response.status_code == 200
            ), f"Unexpected status from {response.url} - {response.text}"
