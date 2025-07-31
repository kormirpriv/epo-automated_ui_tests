import logging
import shutil
import time
from contextlib import contextmanager
from logging import config, getLogger

import os
from typing import Generator

import pytest
import yaml
from pathlib import Path

from utils.api_client import APIClient
from utils.auth import auth_token
from utils.file_downloader import FileDownloader
from utils.file_generators import generate_append_version_excel
from utils.file_uploader import FileUploader
from utils.job_client import JobClient
from utils.report_saver import save_reports
from utils.sftp_client import SFTPClient
from utils.line_configuration import config_lines

logger = getLogger(__name__)

with open(
    os.path.join(
        os.path.realpath(os.path.join(os.getcwd(), os.path.dirname(__file__))),
        "../logging.yml",
    ),
    "r",
) as f:
    config = yaml.safe_load(f.read())
    logging.config.dictConfig(config)


@pytest.fixture(scope="session")
def configuration() -> dict:
    repo_root = Path(__file__).resolve().parent.parent
    config_path = repo_root / "env" / "config.yaml"
    with config_path.open(encoding="utf-8") as file:
        return yaml.safe_load(file)


@pytest.fixture()
def auth_token_admin(configuration: dict) -> str:
    return auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )


@pytest.fixture()
def api_client(configuration: dict, auth_token_admin: str) -> APIClient:
    return APIClient(base_url=configuration["api"]["url"], token=auth_token_admin)


def pytest_runtest_makereport(item, call):
    if call.when == "call":
        if call.excinfo is not None:
            response = getattr(item, "response", None) or getattr(
                item._request.node, "response", None
            )
            if response:
                test_name = item.name
                save_reports(response, test_name)


@pytest.fixture()
def job_client(api_client: APIClient) -> JobClient:
    return JobClient(api_client=api_client)


@pytest.fixture()
def sftp_client(configuration: dict) -> Generator[SFTPClient, None, None]:
    sftp_conn = SFTPClient(
        configuration["sftp"]["host"],
        configuration["sftp"]["user"],
        configuration["sftp"]["password"],
    )
    sftp_conn.connect()
    yield sftp_conn
    sftp_conn.close_connection()


@pytest.fixture(scope="function")
def configure_postage(api_client: APIClient, configuration: dict):
    response = api_client.get("postage/postage-effective-dates")
    response.raise_for_status()
    initial_postage_pk = response.json()[0]["pk"]
    test_postage_pk = configuration.get("postal_configuration").get("postage_pk")
    response = api_client.patch(
        f"postage/postage-effective-dates",
        params={"postage_effective_date_pk": test_postage_pk},
    )
    response.raise_for_status()
    yield
    response = api_client.patch(
        f"postage/postage-effective-dates",
        params={"postage_effective_date_pk": initial_postage_pk},
    )
    response.raise_for_status()


@pytest.fixture(scope="session", autouse=True)
def configure_lines(configuration: dict):
    with config_lines(configuration):
        yield


@pytest.fixture(scope="session", autouse=True)
def hd_configuration(configuration: dict):
    auth_token_admin = auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )
    api_client = APIClient(base_url=configuration["api"]["url"], token=auth_token_admin)
    response = api_client.get("configs/hd-config")
    response.raise_for_status()
    initial_hd_config = response.json()
    hd_config = {
        "use_dll_hd": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("use_dll_hd"),
        "pallet_helper_added_percentage": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("5d_helper_capacity"),
        "pallet_helper_ratio": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("5d_helper_ratio"),
        "aan_saturation_ratio": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("aan_ratio"),
        "aan_depth_hd": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("aan_depth_hd"),
        "aan_depth_hd_plus": configuration.get("postal_configuration")
        .get("hd_configuration")
        .get("aan_depth_hd_plus"),
        "enable_hd_logs": configuration["postal_configuration"]["hd_configuration"][
            "enable_hd_logs"
        ],
        "scheduled_min_std": configuration["postal_configuration"]["hd_configuration"][
            "scheduled_min_std"
        ],
        "scheduled_min_per": configuration["postal_configuration"]["hd_configuration"][
            "scheduled_min_per"
        ],
        "unscheduled_min_per": configuration["postal_configuration"][
            "hd_configuration"
        ]["unscheduled_min_per"],
        "unscheduled_min_std": configuration["postal_configuration"][
            "hd_configuration"
        ]["unscheduled_min_std"],
        "max_pieces": configuration["postal_configuration"]["hd_configuration"][
            "max_pieces"
        ],
    }

    response = api_client.patch(endpoint="configs/hd-config", json=hd_config)
    response.raise_for_status()
    logging.info(f"Added HD configuration for tests - {hd_config}")
    yield
    response = api_client.patch(endpoint="configs/hd-config", json=initial_hd_config)
    response.raise_for_status()
    logging.info(
        f"Restored previous HD configuration after tests - {initial_hd_config}"
    )


@pytest.fixture()
def append_file_configuration(sftp_client: SFTPClient):
    files = sftp_client.list_dir_sorted_by_date(path="./Add-A-Name/Archive")
    xlsx_files = [f for f in files if f.lower().endswith(".xlsx")]
    if not xlsx_files:
        pytest.skip("No files found in ./Add-A-Name/Archive on SFTP.")
    latest_file = xlsx_files[0]
    file = FileDownloader.download_archive_append_files(
        sftp_client=sftp_client, remote_files=[latest_file]
    )[0]
    yield
    logger.info("Starting cleanup - uploading and deleting file.")
    FileUploader.process_files(
        sftp_client=sftp_client,
        local_files=[file],
        dir=Path(__file__).resolve().parent.parent
        / "tests"
        / "data"
        / "append_files"
        / "archive",
        base_path_sftp="./Add-A-Name",
    )
    logger.info(f"Append file {file} restore on sftp server")
    local_target_path = (
        Path(__file__).resolve().parent / "data" / "append_files" / "archive" / file
    )
    if local_target_path.exists():
        local_target_path.unlink()
        logger.info(f"File {file} removed from ./append_files/archive/.")
    else:
        logger.warning(f"File {file} not found at {local_target_path}")


@pytest.fixture()
def append_file_factory(tmp_path: Path, append_file_configuration) -> Path:
    created_files = []

    def _create(version_id: str, imb_seq: int, rows: int = 1):
        file_name = generate_append_version_excel(
            version_id=version_id, imb_seq=imb_seq, rows=rows, output_dir=tmp_path
        )
        file_path = tmp_path / file_name
        created_files.append(file_path)
        return file_path

    yield _create

    for file_path in created_files:
        if file_path.exists():
            file_path.unlink()


GENERATED_DIR = Path(__file__).parent.parent / "tests/data/address_files/generated"


@pytest.fixture(scope="session", autouse=True)
def clean_generated_dir_after_tests(path=GENERATED_DIR):
    yield
    if not path.exists():
        return
    for p in sorted(path.rglob("*"), reverse=True):
        try:
            if p.is_file():
                p.unlink()
            elif p.is_dir():
                p.rmdir()
        except Exception as e:
            logger.info(f"Failed to remove {p}: {e}")
    try:
        path.rmdir()
    except Exception as e:
        logger.info(f"Failed to remove root directory: {e}")


@pytest.fixture()
def mapping_file_factory(tmp_path_factory) -> callable:
    output_dir = (
        Path(__file__).resolve().parent.parent
        / "tests"
        / "data"
        / "generated_mapping_files"
    )
    created_files = []
    template_mapping_file = (
        Path(__file__).resolve().parent.parent
        / "tests"
        / "data"
        / "templates"
        / "address_file_mapping.dmt"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    def _create(file_names: list[str], extension: str):
        for file_name in file_names:
            file_name_with_ext = f"{str(file_name).split(".")[0]}{extension}"
            target_path = output_dir / file_name_with_ext
            shutil.copy(template_mapping_file, target_path)
            created_files.append(file_name_with_ext)

        return created_files

    yield _create

    for file_name in created_files:
        file_path = Path(output_dir / file_name)
        if file_path.exists():
            file_path.unlink()
