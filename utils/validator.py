import zipfile

import pandas as pd

from utils.report_parser import parse_summary_split, parse_report, parse_aan_report


def process_summary_file(summary_file: zipfile, expected_summary: dict) -> list[str]:
    df = pd.read_excel(summary_file, sheet_name="Locations")
    summary = parse_summary_split(df)
    return compare_nested_dicts(expected_summary, summary)


def process_report_file(report_file: zipfile, expected_report: dict) -> list[str]:
    df = pd.read_excel(report_file)
    report = parse_report(df)
    return compare_nested_dicts(expected_report, report)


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


def process_aan_report(report_file: zipfile, expected_report: dict) -> list[str]:
    df = pd.read_csv(report_file)
    report = parse_aan_report(df)

    errors = []
    for i, (expected_row, actual_row) in enumerate(zip(expected_report, report)):
        row_errors = compare_nested_dicts(expected_row, actual_row, path=f"Row {i}")
        errors.extend(row_errors)

    if len(expected_report) != len(report):
        errors.append(
            f"Row count mismatch: expected {len(expected_report)}, got {len(report)}"
        )

    return errors

