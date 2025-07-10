import io
import logging

from utils.sftp_client import SFTPClient


def get_column_imb_seq_from_sftp_csv(
    sftp_client: SFTPClient, test_id: str
) -> list[str]:
    sorted_output_items = sftp_client.list_dir_sorted_by_date(path="./Output")
    folder_name = next((item for item in sorted_output_items if test_id in item), None)
    if not folder_name:
        logging.warning(f"Didn't find folder with test_id: {test_id}")
        return []

    files_inside = sftp_client.list_dir_sorted_by_date(f"./Output/{folder_name}")
    if not files_inside:
        logging.warning(f"Folder {folder_name} is empty.")
        return []

    first_file = files_inside[0]
    remote_path = f"./Output/{folder_name}/{first_file}"
    column_values = []
    with sftp_client.sftp.open(remote_path, "r") as remote_file:
        with io.TextIOWrapper(remote_file, encoding="utf-8") as text_file:
            for line in text_file:
                columns = line.strip().split("\t")
                if len(columns) > 40:
                    column_values.append(columns[40])
    return column_values
