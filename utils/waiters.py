import logging
import time

from utils.job_client import JobClient


def wait_for_completion(
    job_client: JobClient, timeout: int = 600, poll_interval: int = 5
) -> str:
    """
    Waits until the job reaches a terminal state or the timeout is exceeded.

    :param job_client: The JobClient instance with get_job_status().
    :param timeout: Maximum time to wait in seconds (default: 300).
    :param poll_interval: Time between status checks in seconds (default: 5).
    :return: Final job status.
    :raises TimeoutError: If job doesn't finish within timeout.
    """
    start_time = time.time()
    status = job_client.get_job_status()

    while status not in ["COMPLETED", "ERROR", "HD COMPLETED"]:
        if time.time() - start_time > timeout:
            raise TimeoutError(f"Job did not complete within {timeout} seconds.")
        logging.info(f"Waiting... current status: {status}")
        time.sleep(poll_interval)
        status = job_client.get_job_status()

    logging.info(f"Job finished with status: {status}")
    return status
