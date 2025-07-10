import logging
import random
import string
from pathlib import Path

import pandas as pd

from utils.models.append_version_excel_model import AppendVersionExcelModel


def random_prefix(length=5) -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=length))


def generate_append_version_excel(
    version_id: str,
    imb_seq: int,
    rows: int = 1,
    output_dir: Path | str | None = None,
) -> str:
    data = []
    prefix = random_prefix(5)
    for i in range(rows):
        item = AppendVersionExcelModel(
            VER_ID=version_id,
            JOB_ID=f"JOB{i + 1}",
            FIRM="TestFirm",
            IMB_SEQ=str(imb_seq),
            IMB_SRVC_TYPE="271",
            IMB_MID="MID123",
            MSG1="Hello",
            MSG2="World",
            MSG3="150k+ items Ship Free at LampsPlus.com",
            MSG4="Plus, get expert advice without",
            MSG5="leaving your home!",
            MSG6="Online Lighting Design Services",
            MSG7="LampsPlus.com/in-home",
            MSG8="7D55554",
        )
        data.append(item.model_dump(by_alias=False))
    if output_dir is None:
        output_dir = (
            Path(__file__).resolve().parent.parent / "tests" / "data" / "append_files"
        )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    file_name = f"test_append_file_{version_id}_{imb_seq}_{prefix}.xlsx"
    output_path = output_dir / file_name

    df = pd.DataFrame(data)
    df.to_excel(output_path, index=False)
    logging.info(f"Created xlsx file path: {output_path}")
    return file_name
