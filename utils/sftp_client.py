import logging
import time
from functools import wraps
import paramiko
import io
import csv

logger = logging.getLogger(__name__)


def retry(max_attempts=2, delay=2):
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            attempt = 0
            while attempt < max_attempts:
                try:
                    return func(self, *args, **kwargs)
                except Exception as e:
                    attempt += 1
                    if attempt < max_attempts:
                        logger.info(
                            f"Attempt {attempt} failed: {e}. Retrying in {delay}s."
                        )
                        time.sleep(delay)
                        self.connect()
                    else:
                        logger.error(f"Attempt {attempt} failed: {e}. No more retries.")
                        raise

        return wrapper

    return decorator


class SFTPClient:
    def __init__(self, host, user, passwd, max_attempts=2, retry_delay=2):
        self.host = host
        self.user = user
        self.passwd = passwd
        self.max_attempts = max_attempts
        self.retry_delay = retry_delay
        self.transport = None
        self.sftp = None

    def connect(self):
        for attempt in range(self.max_attempts):
            try:
                self.transport = paramiko.Transport((self.host, 22))
                self.transport.connect(None, self.user, self.passwd)
                self.transport.set_keepalive(300)
                self.sftp = paramiko.SFTPClient.from_transport(self.transport)
                return
            except Exception as e:
                logger.warning(
                    f"Connection attempt {attempt} failed: {e}. Retrying in 10s."
                )
                time.sleep(10)
        raise ConnectionError(
            f"Failed to connect to {self.host} after {self.max_attempts} attempts."
        )

    @retry()
    def list_dir(self, path):
        return self.sftp.listdir(path)

    @retry()
    def list_dir_sorted_by_date(self, path: str, reverse: bool = True) -> list[str]:
        files = self.sftp.listdir_attr(path)
        sorted_files = sorted(files, key=lambda f: f.st_mtime, reverse=reverse)
        return [f.filename for f in sorted_files]

    @retry()
    def open(self, remote_path: str, mode: str = "r"):
        return self.sftp.open(remote_path, mode)

    @retry()
    def upload_file(self, local_path, remote_path):
        return self.sftp.put(local_path, remote_path)

    @retry()
    def download_file(self, remote_path, local_path):
        return self.sftp.get(
            remote_path, local_path, max_concurrent_prefetch_requests=64
        )

    @retry()
    def remove_file(self, remote_path):
        return self.sftp.remove(remote_path)

    def close_connection(self):
        if self.sftp:
            self.sftp.close()
            self.sftp = None
        if self.transport:
            self.transport.close()
            self.transport = None

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close_connection()
