import base64
from contextlib import contextmanager
from logging import getLogger
from pathlib import Path

from utils.api_client import APIClient
from utils.auth import auth_token

logger = getLogger(__name__)


def encode_file(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("utf-8")


def get_encoded_files(base_path: Path) -> dict:
    entry_list_path = base_path / "entry_list.csv"
    scf_run_path = base_path / "scf.xlsx"

    return {
        "entry_list_file": {
            "name": entry_list_path.name,
            "content": encode_file(entry_list_path),
        },
        "scf_run_file": {
            "name": scf_run_path.name,
            "content": encode_file(scf_run_path),
        },
    }


def create_facility(
    api_client: APIClient, facility: dict, encoded_files: dict
) -> int | None:
    payload = {
        "name": facility["name"],
        "zip_ranges": facility["zip_ranges"],
        **encoded_files,
    }

    try:
        response = api_client.post("co-mail-facilities", json=payload)
        response.raise_for_status()
        pk = response.json().get("pk")
        if not pk:
            logger.info(f"Response JSON missing 'pk' for facility '{facility['name']}'")
            return None
        logger.info(f"Facility POST '{facility['name']}' successful with pk {pk}")
        return pk

    except Exception as e:
        logger.info(f"Failed to create facility '{facility['name']}': {e}")
        return None


def create_line_configs(api_client, pk: int, line_configs: list[dict]):
    for line_config in line_configs:
        url = f"co-mail-facilities/{pk}/line-configs"
        try:
            response = api_client.post(url, json=line_config)
            response.raise_for_status()
            logger.info(
                f"Line config POST to {url} succeeded with status {response.status_code}"
            )
        except Exception as e:
            logger.warning(f"Failed to POST line config to {url}: {e}")


def configure_facility_and_lines(api_client, facilities: list[dict]):
    base_path = (
        Path(__file__).parent.parent / "tests" / "data" / "facilities_configuration"
    )
    encoded_files = get_encoded_files(base_path)

    if facilities:
        for facility in facilities:
            pk = create_facility(api_client, facility, encoded_files)
            if pk and "line_configs" in facility:
                create_line_configs(api_client, pk, facility["line_configs"])


def remove_facilities(api_client: APIClient) -> list[dict]:
    try:
        response = api_client.get("co-mail-facilities/in-processing-sequence")
        logger.info(f"Response: {response.text}")
        response.raise_for_status()
    except Exception as e:
        logger.warning(f"Failed to get facilities from co-mail facilities: {e}")

    facilities_conf = response.json()

    if not facilities_conf:
        return []

    pks = [facility["pk"] for facility in facilities_conf]
    for pk in pks:
        try:
            res = api_client.delete(f"co-mail-facilities/{pk}")
            res.raise_for_status()
        except Exception as e:
            logger.warning(
                f"Failed to remove facility with pk {pk} from co-mail facilities: {e}"
            )

    return extract_fields(response.json())


def extract_fields(data: list[dict]) -> list[dict]:
    return [
        {
            "pk": item["pk"],
            "name": item["name"],
            "zip_ranges": item["zip_ranges"],
            "line_configs": [
                {
                    "pockets": line["pockets"],
                    "min_quantity_per_line": line["min_quantity_per_line"],
                    "max_quantity_all_lines": line["max_quantity_all_lines"],
                    "grouped_lines": line["grouped_lines"],
                    "is_hd_only": line["is_hd_only"],
                    "solvent_ink": line["solvent_ink"],
                }
                for line in item.get("line_configs", [])
            ],
        }
        for item in data
    ]


@contextmanager
def config_lines(
    configuration: dict,
    name: str = "test_facility",
    pockets: int = 35,
    min_quantity_per_line: int = 1,
    max_quantity_all_lines: int = 4000000,
    grouped_lines: int = 4,
    is_hd_only: bool = False,
    solvent_ink: bool = False,
    config_dict: list = None,
):
    auth_token_admin = auth_token(
        configuration,
        user=configuration.get("token_auth").get("admin_username"),
        pswd=configuration.get("token_auth").get("admin_password"),
    )
    api_client = APIClient(base_url=configuration["api"]["url"], token=auth_token_admin)

    initial_line_configuration = remove_facilities(api_client)

    if config_dict:
        line_configuration = config_dict
    else:
        line_configuration = [
            {
                "name": name,
                "line_configs": [
                    {
                        "pockets": pockets,
                        "min_quantity_per_line": min_quantity_per_line,
                        "max_quantity_all_lines": max_quantity_all_lines,
                        "grouped_lines": grouped_lines,
                        "is_hd_only": is_hd_only,
                        "solvent_ink": solvent_ink,
                    }
                ],
                "zip_ranges": [{"start": "00000", "end": "99999"}],
            }
        ]
    try:
        configure_facility_and_lines(api_client, facilities=line_configuration)
        yield
    finally:
        refreshed_token = auth_token(
            configuration,
            user=configuration.get("token_auth").get("admin_username"),
            pswd=configuration.get("token_auth").get("admin_password"),
        )
        api_client = APIClient(
            base_url=configuration["api"]["url"], token=refreshed_token
        )
        remove_facilities(api_client)
        configure_facility_and_lines(api_client, facilities=initial_line_configuration)
