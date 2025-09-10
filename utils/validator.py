import zipfile

import pandas as pd

from utils.report_parser import parse_summary_split, parse_report, parse_aan_report
from utils.summary_split import (
    load_segment_from_excel,
    parse_lines_summary,
    parse_summary_splits,
    compare_summary_splits,
)


def process_report_file(
    report_file: zipfile.ZipFile, expected_report: dict
) -> list[str]:
    df = pd.read_excel(report_file)
    report = parse_report(df)
    return compare_nested_dicts(expected_report, report)


def process_summary_file(
    summary_file: zipfile.ZipFile, expected_summary: dict
) -> list[str]:
    df = pd.read_excel(summary_file, sheet_name="Locations")
    summary = parse_summary_split(df)
    return compare_nested_dicts(expected_summary, summary)


def process_aan_report(
    report_file: zipfile.ZipFile, expected_report: list[dict]
) -> list[str]:
    df = pd.read_csv(report_file)
    report = parse_aan_report(df)

    errors = []
    for i, (expected_row, actual_row) in enumerate(zip(expected_report, report)):
        errors.extend(compare_nested_dicts(expected_row, actual_row, path=f"Row {i}"))

    if len(expected_report) != len(report):
        errors.append(
            f"Row count mismatch: expected {len(expected_report)}, got {len(report)}"
        )
    return errors


def process_lines_summary_file(
    summary_file: zipfile.ZipFile, expected_summary: dict
) -> list[str]:
    hd_df = load_segment_from_excel(
        summary_file, start_row=2, segment_name="HD SEGMENTS"
    )
    non_hd_df = load_segment_from_excel(
        summary_file, start_row=7, segment_name="NON-HD SEGMENTS"
    )
    df = pd.concat([hd_df, non_hd_df], ignore_index=True)

    df.columns = [str(c).strip() for c in df.columns]
    summary = parse_lines_summary(df)
    return compare_nested_dicts(expected_summary, summary)


def process_summary_splits_file(
    summary_file: zipfile.ZipFile, expected_splits: list[dict]
) -> list[str]:
    raw_df = pd.read_excel(summary_file, sheet_name="Summary Splits", header=None)
    header_row = raw_df.index[
        raw_df.apply(lambda r: r.astype(str).str.contains("Version-ID").any(), axis=1)
    ][0]

    df = pd.read_excel(summary_file, sheet_name="Summary Splits", header=header_row)
    summary = parse_summary_splits(df)

    return compare_summary_splits(expected_splits, summary)


def compare_nested_dicts(expected: dict, actual: dict, path: str = "") -> list[str]:
    errors = []
    for key, expected_value in expected.items():
        full_path = f"{path} -> {key}" if path else key

        if key not in actual:
            errors.append(f"Missing key: '{full_path}'")
            continue

        actual_value = actual[key]
        if isinstance(expected_value, dict) and isinstance(actual_value, dict):
            errors.extend(compare_nested_dicts(expected_value, actual_value, full_path))
        elif expected_value != actual_value:
            errors.append(
                f"Mismatch in '{full_path}': expected {expected_value}, got {actual_value}"
            )
    return errors
