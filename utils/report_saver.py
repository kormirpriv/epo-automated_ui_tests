import io
import zipfile
import datetime
from pathlib import Path


def save_reports(response, test_name):
    project_root = Path(__file__).resolve().parent.parent
    reports_dir = project_root / "data" / "reports"
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    target_dir = Path(reports_dir) / f"{test_name}_{timestamp}"
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(io.BytesIO(response.content)) as z:
            for filename in z.namelist():
                with z.open(filename) as file:
                    filepath = target_dir / filename
                    filepath.parent.mkdir(parents=True, exist_ok=True)
                    with open(filepath, "wb") as f:
                        f.write(file.read())
    except Exception as e:
        (target_dir / "ERROR.txt").write_text(f"Could not extract ZIP: {e}")
