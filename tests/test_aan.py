import contextlib
import io
import json
import logging
import zipfile
from pathlib import Path

import pytest

from tests.conftest import mapping_file_factory
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.line_configuration import config_lines
from utils.sftp_client import SFTPClient
from utils.validator import (
    process_summary_file,
    process_report_file,
    process_aan_report,
    process_lines_summary_file,
    process_summary_splits_file,
)
from utils.waiters import wait_for_completion

logger = logging.getLogger(__name__)


class TestJobOptimizationAddANameReport:

    with open(
        str(Path(__file__).parent.parent / "tests/data/test_cases_aan.json"),
        encoding="utf-8",
    ) as f:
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

    @pytest.mark.parametrize(
        "local_files, bct_file_path, line_config, attributes, expected_results, test_id",
        test_cases,
        ids=test_ids,
    )
    def test_optimize_aan(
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

        with config_lines(configuration, config_dict=line_config):
            file_path = str(Path(__file__).parent.parent / bct_file_path)
            append_file_path = append_file_factory("FAK001", 1000)
            FileUploader.process_files(
                sftp_client,
                dir=append_file_path.parent,
                base_path_sftp="./Add-A-Name",
                local_files=[append_file_path.name],
            )
            address_dir = str(
                Path(__file__).parent.parent / "tests/data/address_files/add_a_name"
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
                    / "add_a_name"
                ),
                local_files=local_files,
            )

            job_client.create_job(
                name=f"test_{test_id}", file_path=file_path, notes="automated_test"
            )
            add_a_name_amount = attributes.get("add_a_name_amount", 0)
            job_client.set_job_attributes(
                job_client.pk, add_a_name_amount=add_a_name_amount
            )
            response = job_client.optimize_job(job_client.pk, optimization_type="FULL")
            logging.info(response.json()["message"])

            assert (
                response.status_code == 200
            ), f"Unexpected status from {response.url} - {response.text}"
            status = wait_for_completion(
                job_client,
                timeout=configuration.get("postal_configuration").get("job_timeout"),
            )

            assert status in [
                "HD COMPLETED",
                "COMPLETED",
            ], f"Unexpected status for job: {job_client.pk}"

            response = job_client.get_reports(job_client.pk)
            assert (
                response.status_code == 200
            ), f"Unexpected status from {response.url} - {response.text}"
            request.node.response = response
            with zipfile.ZipFile(io.BytesIO(response.content)) as z:
                assert z.namelist(), "Empty zip directory"
                for filename in z.namelist():
                    with z.open(filename) as file:
                        content = file.read()
                        assert content, f"File {filename} from {response.url} is empty."
                        file.seek(0)
                        if filename.endswith(".csv"):
                            # validates aan bundle summary report
                            if "BUNDLE SUMMARY" in filename:
                                errors = process_aan_report(
                                    file,
                                    expected_results["aan_reports"]["bundle_summary"],
                                )
                            # validates aan by version report
                            elif "Version" in filename:
                                errors = process_aan_report(
                                    file, expected_results["aan_reports"]["by_version"]
                                )
                            # validates aan summary report
                            elif "Summary" in filename:
                                errors = process_aan_report(
                                    file, expected_results["aan_reports"]["summary"]
                                )
                        # validates summary split report
                        elif expected_results["summary"] in filename:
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
                            # validates version report
                            errors = process_report_file(
                                file, expected_results[filename]
                            )

                        assert (
                            not errors
                        ), f"Mismatches found in report {filename}:\n" + "\n".join(
                            errors
                        )

    def test_aan_wrong_version_id(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        configuration: dict,
        append_file_factory,
        mapping_file_factory,
    ):
        IMB_SEQ_START = 100
        test_id = "test_aan_wrong_version_id"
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
                / "tests"
                / "data"
                / "bct_files"
                / "add_a_name"
                / "test_add_a_name_100_27006.xlsx"
            )
            append_file_path = append_file_factory("wrong_id", IMB_SEQ_START)

            FileUploader.process_files(
                sftp_client,
                dir=append_file_path.parent,
                base_path_sftp="./Add-A-Name",
                local_files=[append_file_path.name],
            )

            files = mapping_file_factory(
                ["test_add_a_name_100_27006.csv"], extension=".dmt"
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
                    / "add_a_name"
                ),
                local_files=["test_add_a_name_100_27006.csv"],
            )
            # Create and configure job
            job_client.create_job(
                name=f"test_{test_id}", file_path=str(file_path), notes="automated_test"
            )
            job_client.set_job_attributes(
                job_client.pk, add_a_name_amount=25, scheduled=True
            )

            # Optimize job
            response = job_client.optimize_job(job_client.pk, optimization_type="FULL")
            try:
                assert (
                    response.status_code == 400
                ), f"Unexpected status from {response.url} - {response.text}"

                assert (
                    "there is no version in the append file"
                    in response.json()["message"].lower()
                ), f"Unexpected error message: {response.json()}"
            # Remove draft job after test
            finally:
                job_client.delete()
