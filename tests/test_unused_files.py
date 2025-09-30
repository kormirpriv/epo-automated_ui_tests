import io
import logging
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from tests.conftest import mapping_file_factory, api_client
from utils.api_client import APIClient
from utils.api_models.unused_files import UnusedFile
from utils.file_uploader import FileUploader
from utils.sftp_client import SFTPClient

logger = logging.getLogger(__name__)

base_dir = str(
    Path(__file__).resolve().parent.parent
    / "tests"
    / "data"
    / "address_files"
    / "pallet_level"
)
address_file = "v3_mix_scf_crp.csv"
export_columns = ["File Name", "Updated Date", "Version Id", "Quantity"]
base_data_dir = Path(__file__).resolve().parent.parent / "tests" / "data"
generated_mapping_dir = str(base_data_dir / "generated_mapping_files")


@pytest.fixture
def upload_test_files(
    sftp_client: SFTPClient, api_client: APIClient, mapping_file_factory
) -> list[str]:
    mapping_files = mapping_file_factory([address_file], extension=".dmt")
    FileUploader.process_files(
        sftp_client=sftp_client,
        dir=generated_mapping_dir,
        local_files=mapping_files,
    )

    yield FileUploader.process_files(
        sftp_client=sftp_client,
        dir=base_dir,
        local_files=[address_file],
    )

    unused_files = get_unused_files(api_client)
    pk = find_pk_by_filename(unused_files, address_file)
    if pk:
        response = api_client.delete(endpoint=f"/addresses/files/unused/{pk}")
        response.raise_for_status()
        logger.info(f"Unused file {pk} deleted")


def get_unused_files(api_client: APIClient) -> list[UnusedFile]:
    response = api_client.get(endpoint="addresses/files/unused")
    if response.status_code != 200:
        raise AssertionError(
            f"Unexpected status code: {response.status_code}, text: {response.text}"
        )

    try:
        return [UnusedFile(**item) for item in response.json()]
    except ValidationError as e:
        logger.error(f"Unexpected response for get 'addresses/files/unused': {e}")
        raise AssertionError(e)


def find_pk_by_filename(unused_files: list[UnusedFile], filename: str) -> int | None:
    return next((uf.pk for uf in unused_files if uf.file_name == filename), None)


class TestUnusedFiles:

    def test_delete_unused_file(
        self,
        upload_test_files: list[str],
        api_client: APIClient,
    ):
        unused_files = get_unused_files(api_client)
        pk = find_pk_by_filename(unused_files, address_file)
        assert (
            pk is not None
        ), f"Uploaded {address_file}, but cannot find it in unused files"

        response = api_client.delete(endpoint=f"/addresses/files/unused/{pk}")
        assert (
            response.status_code == 204
        ), f"Unexpected status code: {response.status_code}, text: {response.text}"

        unused_files = get_unused_files(api_client)
        pk = find_pk_by_filename(unused_files, address_file)
        assert pk is None, f"Deleted {address_file}, but still found it in unused files"

    def test_export_unused_files_report(
        self,
        upload_test_files: list[str],
        api_client: APIClient,
    ):
        response = api_client.get(
            endpoint="addresses/files/unused/export?output_format=xlsx"
        )
        assert (
            response.status_code == 200
        ), f"Unexpected status code: {response.status_code}"
        assert response.headers["Content-Type"] == (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ), f"Unexpected content type: {response.headers['Content-Type']}"

        df = pd.read_excel(io.BytesIO(response.content))
        assert list(df.columns) == export_columns, f"Unexpected columns: {df.columns}"
        assert len(df) > 1, "Exported file is empty"
