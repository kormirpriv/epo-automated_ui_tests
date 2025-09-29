import gzip
import shutil
import tempfile
import datetime
from logging import getLogger
import os
import time
from pathlib import Path

from utils.sftp_client import SFTPClient

logger = getLogger(__name__)


class FileUploader:

    @staticmethod
    def file_exists(
        sftp_client: SFTPClient, remote_directory: str, remote_filename: str
    ):
        remote_stem = Path(remote_filename).stem
        for f in sftp_client.list_dir(remote_directory):
            if remote_stem in f.split("-")[0]:
                return True, f
        return False, ""

    @staticmethod
    def upload_address_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        local_dir: str,
        remote_target_path: str = "/Input/",
    ) -> list[str]:
        uploaded_files = []
        for file in local_files:
            local_file_path = (
                Path(file) if os.path.isabs(file) else Path(local_dir) / file
            )
            if os.path.isfile(local_file_path):
                remote_target = os.path.join(remote_target_path, file)
                logger.info(
                    f"Starting upload files from: {local_file_path} to: {remote_target}."
                )

                sftp_client.upload_file(local_file_path, remote_target)
                uploaded_files.append(file)

        return uploaded_files

    @staticmethod
    def upload_append_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        local_dir: str | Path | None = None,
        remote_target_path: str = "/Input/",
    ) -> list[str]:
        uploaded_files = []

        if local_dir is None:
            local_dir = (
                Path(__file__).resolve().parent.parent
                / "tests"
                / "data"
                / "append_files"
            )
        else:
            local_dir = Path(local_dir)
        for file in local_files:
            local_file_path = local_dir / file
            if local_file_path.is_file():
                remote_target = os.path.join(remote_target_path, file)
                logger.info(
                    f"Starting upload files from: {local_file_path} to: {remote_target}."
                )
                sftp_client.upload_file(str(local_file_path), remote_target)
                uploaded_files.append(file)

        return uploaded_files

    @staticmethod
    def parse_file_timestamp(filename: str) -> datetime:
        """Parsing timestamp from file name , uses of the name part after "-"."""
        stem = Path(filename).stem
        timestamp_str = stem.split("-", 1)[1]
        ts = datetime.datetime.fromisoformat(timestamp_str)
        if ts.tzinfo is None:
            local_tz = datetime.now().astimezone().tzinfo
            ts = ts.replace(tzinfo=local_tz)
        return ts

    @staticmethod
    def get_latest_address_file(
        sftp_client, directory: str, file: str, time_start: datetime
    ) -> str | None:
        """Return the newest file from directory with ts gt time_start"""
        if hasattr(sftp_client, "listdir"):
            files = sftp_client.listdir(directory)
        elif hasattr(sftp_client, "list_dir"):
            files = sftp_client.list_dir(directory)
        else:
            raise AttributeError("SFTP client doesn't support listing of directory")
        if time_start.tzinfo is None:
            local_tz = datetime.datetime.now().astimezone().tzinfo
            time_start = time_start.replace(tzinfo=local_tz)
        prefix = Path(file).stem
        ext = Path(file).suffix.lstrip(".")
        candidates = [
            f
            for f in files
            if f.startswith(prefix + "-")
            and FileUploader.parse_file_timestamp(f) > time_start
            and Path(f).suffix.lstrip(".").lower() == ext.lower()
        ]

        if not candidates:
            return None
        latest_file = max(candidates, key=FileUploader.parse_file_timestamp)
        logger.info(f"GET latest file from ARCHIVE: {latest_file}")
        return latest_file

    @staticmethod
    def wait_for_file_status(
        sftp_client: SFTPClient,
        file: str,
        archive_dir: str,
        error_dir: str,
        input_dir: str,
        max_wait: int = 300,
        sleep_time: int = 5,
        check_in_error: bool = False,
    ) -> tuple[str | None, str | None]:
        start_time = datetime.datetime.now()
        waited_time = 0
        filename = Path(file)
        file_name = filename.stem
        while waited_time < max_wait:
            archive_file_name = FileUploader.get_latest_address_file(
                sftp_client, archive_dir, file, start_time
            )
            in_input = FileUploader.get_latest_address_file(
                sftp_client, input_dir, file, start_time
            )

            if archive_file_name and not in_input:
                return archive_file_name, None

            if check_in_error:
                error_file_name = FileUploader.get_latest_address_file(
                    sftp_client, error_dir, file, start_time
                )
                if error_file_name:
                    return None, error_file_name

            time.sleep(sleep_time)
            waited_time += sleep_time

        return None, None

    @staticmethod
    def process_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        dir: str = "",
        max_wait: int = 60,
        check_in_error: bool = False,
        base_path_sftp: str = ".",
    ):
        base_path_sftp = base_path_sftp.rstrip("/")
        archive_dir = f"{base_path_sftp}/Archive/"
        error_dir = f"{base_path_sftp}/Error/"
        input_dir = f"{base_path_sftp}/Input/"

        uploaded_files = (
            FileUploader.upload_address_files(
                sftp_client=sftp_client,
                local_files=local_files,
                local_dir=dir,
                remote_target_path=input_dir,
            )
            if base_path_sftp == "."
            else FileUploader.upload_append_files(
                sftp_client=sftp_client,
                local_files=local_files,
                local_dir=dir,
                remote_target_path=input_dir,
            )
        )

        archive_files = []
        error_files = []

        if "generated_mapping_files" not in str(dir):

            for file in uploaded_files:
                logger.info(msg=f"Processing {file}")

                archive_file, error_file = FileUploader.wait_for_file_status(
                    sftp_client=sftp_client,
                    file=file,
                    archive_dir=archive_dir,
                    error_dir=error_dir,
                    input_dir=input_dir,
                    max_wait=max_wait,
                    check_in_error=check_in_error,
                )

                if archive_file:
                    archive_files.append(archive_file)
                elif error_file:
                    error_files.append(error_file)

        return archive_files, error_files, uploaded_files

    @staticmethod
    def process_gzip_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        dir: str = "",
        max_wait: int = 300,
        check_in_error: bool = False,
        base_path_sftp: str = ".",
    ):
        base_path_sftp = base_path_sftp.rstrip("/")
        archive_dir = f"{base_path_sftp}/Archive/"
        error_dir = f"{base_path_sftp}/Error/"
        input_dir = f"{base_path_sftp}/Input/"
        with tempfile.TemporaryDirectory() as temp_dir:
            gzipped_files: list[str] = []
            for file_path_str in local_files:
                file_name = Path(file_path_str).name
                if file_name.lower().endswith((".dmt", ".fmt")):
                    logger.debug(f"Skipped files: {file_name}")
                    continue
                full_file_path = (Path(dir) / file_name).resolve()
                if not full_file_path.exists():
                    logger.warning(f"File doesn't exist: {full_file_path}")
                    continue
                gz_temp_path = Path(temp_dir) / (file_name)
                try:
                    with open(full_file_path, "rb") as f_in, gzip.open(
                        gz_temp_path, "wb"
                    ) as f_out:
                        shutil.copyfileobj(f_in, f_out)
                    gzipped_files.append(gz_temp_path.name)
                    logger.debug(f"Gzipped file: {file_name}")
                except Exception as e:
                    logger.error(f"Error with gzip {file_name}: {e}")
                    continue

            uploaded_files = (
                FileUploader.upload_address_files(
                    sftp_client=sftp_client,
                    local_files=gzipped_files,
                    local_dir=temp_dir,
                    remote_target_path=input_dir,
                )
                if base_path_sftp == "."
                else FileUploader.upload_append_files(
                    sftp_client=sftp_client,
                    local_files=local_files,
                    local_dir=dir,
                    remote_target_path=input_dir,
                )
            )

            archive_files = []
            error_files = []

            if "generated_mapping_files" not in str(dir):

                for file in uploaded_files:
                    logger.info(msg=f"Processing {file}")

                    archive_file, error_file = FileUploader.wait_for_file_status(
                        sftp_client=sftp_client,
                        file=file,
                        archive_dir=archive_dir,
                        error_dir=error_dir,
                        input_dir=input_dir,
                        max_wait=max_wait,
                        check_in_error=check_in_error,
                    )

                    if archive_file:
                        archive_files.append(archive_file)
                    elif error_file:
                        error_files.append(error_file)

        return archive_files, error_files, uploaded_files
