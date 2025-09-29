import json
import logging
from pathlib import Path

import pytest

from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.sftp_client import SFTPClient


logger = logging.getLogger(__name__)


class TestUploadFileExtention:
    with open(
        str(
            Path(__file__).parent.parent
            / "tests/data/test_cases_address_files_extention.json"
        ),
        encoding="utf-8",
    ) as f:
        raw_data = json.load(f)
        test_cases = [
            (d["local_files"], d["id"], d["mapping_template_file"]) for d in raw_data
        ]
        test_ids = [d["id"] for d in raw_data]

    @pytest.mark.parametrize(
        "local_files, test_id, mapping_template_file",
        test_cases,
        ids=test_ids,
    )
    def test_address_file_extention(
        self,
        job_client: JobClient,
        sftp_client: SFTPClient,
        local_files: list[str],
        mapping_template_file: str,
        test_id: str,
        request,
        configuration: dict,
        mapping_file_factory,
    ):
        base_data_dir = Path(__file__).resolve().parent.parent / "tests" / "data"
        generated_mapping_dir = base_data_dir / "generated_mapping_files"
        extensions_dir = base_data_dir / "address_files" / "extensions"
        mapping_files = mapping_file_factory(
            local_files,
            extension=Path(mapping_template_file).suffix,
            template_file=mapping_template_file,
        )
        FileUploader.process_files(
            sftp_client=sftp_client,
            dir=str(generated_mapping_dir),
            local_files=mapping_files,
        )

        archive_files, error_files, uploaded_files = FileUploader.process_files(
            sftp_client=sftp_client,
            dir=str(extensions_dir),
            local_files=local_files,
        )
        assert (
            not error_files
        ), f"Errors caught during uploading address files: {error_files}"
        assert archive_files, "Uploaded file not found in Archive"
        assert all(
            any(Path(exp).stem in act for act in archive_files)
            for exp in uploaded_files
        ), f"Uploaded files are different than expected: {archive_files}"
