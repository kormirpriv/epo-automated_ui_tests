import math
import os
from typing import List

import numpy as np
import pandas as pd
from pathlib import Path

from pandas import DataFrame

current_dir = Path(__file__).parent.parent


def parse_report(
    report: DataFrame,
) -> dict:

    title = report.iloc[2, 3]
    class_type = report.iloc[4, 3]
    piece_weight = report.iloc[3, 10]

    def extract_block(
        report: DataFrame, row_range: slice, col_indices: list[int], labels: list[str]
    ) -> dict[str, dict]:
        block = report.iloc[row_range, col_indices]
        keys = ["before_non_hd", "after_non_hd", "before_hd", "after_hd"]
        data = {}
        for i, label in enumerate(labels):
            row = {
                key: block.iloc[i, col_idx]
                for key, col_idx in zip(keys, range(len(col_indices)))
            }
            row["before_total"] = row["before_non_hd"] + row["before_hd"]
            row["after_total"] = row["after_non_hd"] + row["after_hd"]
            data[label] = row

        return data

    entry_levels_labels = [
        "ddu_entry_level",
        "scf_entry_level",
        "adc_entry_level",
        "ndc_entry_level",
        "origin_entry_level",
    ]
    entry_levels = extract_block(
        report, slice(11, 16), [3, 5, 8, 10], entry_levels_labels
    )

    sortation_labels = [
        "firm",
        "cr_sat",
        "cr_hd_plus",
        "cr_hd",
        "cr_basic",
        "five_digit",
        "three_digit",
        "adc",
        "mxd",
        "presorted",
        "non_presorted",
    ]
    sortation = extract_block(report, slice(19, 30), [3, 5, 8, 10], sortation_labels)

    containerization_discount_labels = [
        "scf_non_cr",
        "delivery_sort",
        "scf_discount_cr",
    ]
    containerization_discount = extract_block(
        report, slice(33, 36), [3, 5, 8, 10], containerization_discount_labels
    )

    estimated_postage_labels = ["a", "b", "c", "d", "e", "f"]
    row_slice = slice(39, 45)

    postage = extract_block(report, row_slice, [3, 5, 8, 10], estimated_postage_labels)

    return {
        "entry_levels": entry_levels,
        "sortation": sortation,
        "containerization_discount": containerization_discount,
        "postage": postage,
    }


def parse_summary_split(df: DataFrame) -> dict:
    result = {}
    for index, row in df.iterrows():
        file_name = row["File Name"]
        result[file_name] = {
            "firm": row["FIRM"],
            "SAT": row["SAT"],
            "HD_plus": row["HD+"],
            "HD": row["HD"],
            "CR": row["CR"],
            "five_digit": row["5D"],
            "three_digit": row["3D"],
            "MXD": row["MXD"],
            "ADC": row["ADC"],
        }

    return result


def parse_aan_report(report: DataFrame) -> list[dict]:
    records = report.to_dict(orient="records")

    normalized = []
    for row in records:
        clean_row = {
            key: normalize_value(val)
            for key, val in row.items()
            if not key.startswith("Unnamed")
        }
        normalized.append(clean_row)

    return normalized


def normalize_value(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if isinstance(value, np.generic):
        return value.item()
    return value
