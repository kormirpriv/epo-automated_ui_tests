from logging import getLogger
import os
from pathlib import Path

from utils.sftp_client import SFTPClient

logger = getLogger(__name__)


class FileDownloader:

    @staticmethod
    def download_archive_append_files(
        sftp_client: SFTPClient,
        remote_files: list[str],
        remote_output_dir: str = "./Add-A-Name/Archive",
    ) -> list[str]:
        """
        Download files from the SFTP ./Archive directory to a local directory,
        stripping the last hyphen-separated part (timestamp) from filenames.

        Returns:
            list[str]: List of local paths to downloaded files.
        """
        downloaded_files = []
        local_target_path = (
            Path(__file__).resolve().parents[1]
            / "tests"
            / "data"
            / "append_files"
            / "archive"
        )
        local_target_path.mkdir(parents=True, exist_ok=True)

        for remote_filename in remote_files:
            remote_path = f"{remote_output_dir}/{remote_filename}"

            base, ext = os.path.splitext(remote_filename)
            first_part = base.split("-")[0]
            clean_name = first_part + ext

            local_path = str(local_target_path / clean_name)

            try:
                sftp_client.download_file(remote_path, local_path)
                logger.info(f"Downloaded {remote_path} to {local_path}")
                downloaded_files.append(clean_name)
            except Exception as e:
                logger.error(f"Failed to download {remote_path}: {e}")

        return downloaded_files
