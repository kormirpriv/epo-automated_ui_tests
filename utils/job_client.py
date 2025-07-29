import logging
import time

from requests import Response
from requests.exceptions import HTTPError
from utils.api_client import APIClient


class JobClient:
    def __init__(self, api_client: APIClient):
        self.api = api_client
        self.pk = None
        self.status = None

    def create_job(self, name: str, file_path: str, notes: str = "") -> str:
        max_attempts = 3
        delay = 10

        for attempt in range(1, max_attempts + 1):
            try:
                with open(file_path, "rb") as f:
                    files = {
                        "file": (file_path.split("/")[-1], f),
                    }
                    data = {
                        "name": name,
                        "notes": notes,
                    }
                    logging.info(
                        f"Attempt {attempt}: Creating job with file {file_path}"
                    )
                    response = self.api.post("jobs", files=files, data=data)
                    response.raise_for_status()
                    self.pk = response.json()
                    logging.info(f"Job created successfully: {self.pk}")
                    return self.pk

            except HTTPError as e:
                logging.warning(
                    f"Attempt {attempt} failed: {e}\n"
                    f"Response body: {getattr(e.response, 'text', 'No response')}"
                )

            if attempt < max_attempts:
                time.sleep(delay)
            else:
                logging.error(f"All {max_attempts} attempts to create job failed.")
                raise RuntimeError("Failed to create job after multiple attempts")

    def get_job(self, job_id: str) -> dict:
        job_id = self.pk if self.pk else job_id
        response = self.api.get(f"jobs/{job_id}")
        response.raise_for_status()
        data = response.json()
        return data

    def delete(self):
        response = self.api.delete(f"jobs/{self.pk}/draft")
        response.raise_for_status()
        logging.info(f"Removed draft job: {self.pk}")

    def get_job_status(self, job_id=None) -> str:
        job_id = self.pk if self.pk else job_id
        status = self.get_job(job_id).get("status")
        self.status = status
        return self.status

    def set_job_attributes(self, job_id: str, **kwargs) -> dict:
        attributes = self._prepare_attributes(job_id, **kwargs)
        endpoint = f"jobs/{job_id}/versions-metadata/set-attrs"
        response = self.api.post(endpoint, json=attributes)
        if response.status_code != 200:
            logging.error(f"Set attributes failed: {response.text}")
            response.raise_for_status()
        logging.info(f"Job {job_id} set attributes: {attributes}")
        return response.json()

    def optimize_job(self, job_id: str, optimization_type: str) -> Response:
        payload = {"optimization_type": optimization_type}
        return self.api.post(f"jobs/{job_id}/schedule-optimization-job", json=payload)

    def _get_co_mail_facilities(self) -> list[dict]:
        response = self.api.get("co-mail-facilities/slim")
        response.raise_for_status()
        data = response.json()
        return data

    def _get_address_files(self, job_id: str) -> list[dict]:
        response = self.api.get(f"jobs/{job_id}/address-files")
        response.raise_for_status()
        return response.json()

    def _prepare_attributes(
        self,
        job_id: str,
        scheduled: bool = True,
        is_hd_only: bool = False,
        solvent_ink: bool = False,
        cr_bundle_protection_enabled: bool = False,
        scf_pallet_protection_enabled: bool = False,
        adc_ndc_pallet_protection_enabled: bool = False,
        add_a_name_amount: int = 0,
        optimize: bool = True,
    ):
        co_mail_facilities_pks = [
            co_mail_facility["pk"]
            for co_mail_facility in self._get_co_mail_facilities()
        ]
        attributes = [
            {
                "scheduled": scheduled,
                "is_hd_only": is_hd_only,
                "solvent_ink": solvent_ink,
                "cr_bundle_protection_enabled": cr_bundle_protection_enabled,
                "scf_pallet_protection_enabled": scf_pallet_protection_enabled,
                "adc_ndc_pallet_protection_enabled": adc_ndc_pallet_protection_enabled,
                "pk": address_file["versions"][0]["pk"],
                "add_a_name_amount": add_a_name_amount,
                "co_mail_facilities_pks": co_mail_facilities_pks,
                "optimize": optimize,
            }
            for address_file in self._get_address_files(job_id)
        ]
        return attributes

    def get_reports(self, job_id: str):
        try:
            response = self.api.get(f"jobs/{job_id}/reports")
            response.raise_for_status()
        except HTTPError as e:
            logging.error(
                f"Request failed: {e}\nResponse body:\n{getattr(e.response, 'text', 'No response')}"
            )
            raise
        return response
