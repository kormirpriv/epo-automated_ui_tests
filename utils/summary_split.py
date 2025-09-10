import pandas as pd


def parse_lines_summary(df: pd.DataFrame) -> dict:
    result = {}
    for _, row in df.iterrows():
        segment = row["SEGMENT"]
        label = row[df.columns[1]]  # Scheduled / Unscheduled
        metrics = row.iloc[2:].to_dict()

        metrics = {k: (0 if pd.isna(v) else int(v)) for k, v in metrics.items()}
        result.setdefault(segment, {})

        if all(val == 0 for val in metrics.values()):
            result[segment][label] = "ALL_ZERO"
        else:
            result[segment][label] = metrics
    return result


def expand_all_zero(row_dict: dict, columns: list[str]) -> dict:
    if row_dict == "ALL_ZERO":
        return {col: 0 for col in columns}
    return row_dict


def load_segment_from_excel(
    path: str, start_row: int, segment_name: str
) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name="Lines Summary", header=start_row, nrows=2)
    df.insert(0, "SEGMENT", segment_name)
    return df


def parse_summary_splits(df: pd.DataFrame) -> list[dict]:
    df.columns = [str(c).strip() for c in df.columns]
    result = []
    for _, row in df.iterrows():
        if pd.isna(row.get("Version-ID")):
            continue
        result.append(
            {
                "Version-ID": str(row["Version-ID"]).strip(),
                "Line Appears On": int(row["Line Appears On"]),
                "Quantity": int(row["Quantity"]),
            }
        )
    return result


def compare_summary_splits(expected: list[dict], actual: list[dict]) -> list[str]:
    errors = []
    actual_map = {item["Version-ID"]: item for item in actual}
    for exp in expected:
        vid = exp["Version-ID"]
        if vid not in actual_map:
            errors.append(f"Missing Version-ID {vid}")
            continue
        act = actual_map[vid]
        for key, exp_val in exp.items():
            act_val = act.get(key)
            if act_val != exp_val:
                errors.append(
                    f"Mismatch for {vid} → {key}: expected {exp_val}, got {act_val}"
                )
    return errors
