import logging
import os
import time
from pathlib import Path

from utils.sftp_client import SFTPClient

logger = logging.getLogger(__name__)

ARCHIVE_DIR = "./Archive/"
ERROR_DIR = "./Error/"
REMOTE_TARGET_PATH = "/Input/"


class FileUploader:

    @staticmethod
    def file_exists(
        sftp_client: SFTPClient, remote_directory: str, remote_filename: str
    ):
        for f in sftp_client.list_dir(remote_directory):
            if remote_filename.split(".")[0] in f.split("-")[0]:
                return True, f
        return False, ""

    @staticmethod
    def upload_address_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        dir: str,
        remote_target_path: str = "/Input/",
    ) -> list[str]:
        uploaded_files = []
        local_dir = (
            Path(__file__).resolve().parent.parent
            / "tests"
            / "data"
            / "address_files"
            / dir
        )
        for file in local_files:
            local_file_path = os.path.join(local_dir, file)
            if os.path.isfile(local_file_path):
                remote_target = os.path.join(remote_target_path, file)
                sftp_client.upload_file(local_file_path, remote_target)
                uploaded_files.append(file)

        return uploaded_files

    @staticmethod
    def process_files(
        sftp_client: SFTPClient,
        local_files: list[str],
        dir: str = "",
        max_wait: int = 300,
        check_in_error: bool = False,
    ):
        uploaded_files = FileUploader.upload_address_files(
            sftp_client, local_files, dir
        )

        error_files = []
        archive_files = []

        for file in uploaded_files:
            logger.info(msg=f"Processing {file}")
            sleep_time = 5
            waited_time = 0

            while waited_time < max_wait:
                in_archive, archive_file_name = FileUploader.file_exists(
                    sftp_client, ARCHIVE_DIR, file
                )
                in_input, input_file_name = FileUploader.file_exists(
                    sftp_client, REMOTE_TARGET_PATH, file
                )
                if in_archive and not in_input:
                    archive_files.append(archive_file_name)
                    break

                if check_in_error:
                    in_error, error_file_name = FileUploader.file_exists(
                        sftp_client, ERROR_DIR, file
                    )
                    if in_error:
                        error_files.append(error_file_name)
                        break

                time.sleep(sleep_time)
                waited_time += sleep_time

        return archive_files, error_files, uploaded_files
