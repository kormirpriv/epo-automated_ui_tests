from .adress_generator import FileGenerator

from pathlib import Path
from typing import List, Tuple, Dict, Any
import json


def load_raw_test_cases(json_path: Path) -> List[Dict[str, Any]]:
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)


def generate_test_case_files(
    raw_data: List[Dict[str, Any]],
    address_template: Path,
    bct_template: Path,
    output_dir: Path,
) -> Tuple[List[Tuple[List[str], str, dict, str]], List[str]]:
    generator = FileGenerator(output_dir=str(output_dir))
    test_cases = []
    test_ids = []

    for d in raw_data:
        test_id = d["id"]
        local_files_config = d["local_files"]

        generated_local_files = []
        bct_path = None
        address_files_dir = ""

        if isinstance(local_files_config, list):
            # Use pre-existing local files, verify if they exist
            for f in local_files_config:
                file_path = Path(f)
                address_files_dir = str(
                    Path(__file__).parent.parent
                    / "tests/data/address_files/pallet_level"
                )
                generated_local_files.append(file_path)

            bct_path = str(d["bct_file_path"])

        elif isinstance(local_files_config, dict):
            bct_entries = []
            address_files_dir = str(
                Path(__file__).parent.parent / "tests/data/address_files/generated"
            )

            for version_name, cfg in local_files_config.items():
                unique_flags = {
                    k.replace("_unique", ""): v
                    for k, v in cfg.items()
                    if k.endswith("_unique")
                }

                csv_path = generator.generate_address_file(
                    template_path=str(address_template),
                    count=cfg["Quantity"],
                    version_name=version_name,
                    test_case_id=test_id,
                    unique_flags=unique_flags,
                    all_rows_identical=False,
                )

                filename = Path(csv_path).name
                generated_local_files.append(filename)

                bct_entries.append(
                    {
                        "version_name": version_name,
                        "version_id": version_name,
                        "quantity": cfg["Quantity"],
                        "actual_qty": cfg["Quantity"],
                        "weight": cfg["Weight"],
                        "filename": filename,
                    }
                )

            bct_path = generator.generate_bct(
                template_path=str(bct_template),
                entries=bct_entries,
                test_case_id=test_id,
            )
            bct_path = str(bct_path)

        else:
            raise ValueError(
                f"Invalid format for 'local_files' in test case: {test_id}"
            )

        test_cases.append(
            (generated_local_files, bct_path, d["results"], test_id, address_files_dir)
        )
        test_ids.append(test_id)

    return test_cases, test_ids
