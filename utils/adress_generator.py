import pandas as pd
import random
import string
from pathlib import Path


class FileGenerator:
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.field_map = {
            "version_id": 32,
            "zip": 98,
            "zip4": 100,
            "dpbc": 102,
            "cart": 99,
            "lot": 104,
            "dsf2_residence_ind": 194,
        }

    def _generate_suffix(self, length: int = 1):
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))

    def _random_cart(self):
        letter = random.choice(string.ascii_uppercase)
        number = random.randint(0, 999)
        return f"{letter}{number:03d}"

    def _random_zip(self, base_zip: int = 123):
        if base_zip and len(str(base_zip)) >= 3:
            prefix = str(base_zip)[:3]
        else:
            prefix = str(random.randint(100, 999))  # fallback if base is missing
        suffix = f"{random.randint(0, 99):02d}"  # two digits
        return prefix + suffix

    def _random_zip4(self):
        return str(random.randint(1000, 9999))

    def _generate_value(self, field_name: str):
        if field_name == "cart":
            return self._random_cart()
        if field_name == "zip":
            return self._random_zip()
        if field_name == "zip4":
            return self._random_zip4()
        if field_name == "dpbc":
            return f"{random.randint(0, 99):02d}"  # 2-digit zero-padded
        if field_name == "lot":
            return f"{random.randint(0, 9999):04d}"  # 4-digit zero-padded
        return "".join(random.choices(string.ascii_letters + string.digits, k=6))

    def _prepare_unique_values(self, field, base_value, unique_spec, count):

        if unique_spec is False or unique_spec is None:
            # No uniqueness - use base value for all rows
            return [base_value] * count

        if unique_spec is True:
            # Fully unique values
            return [self._generate_value(field) for _ in range(count)]

        if isinstance(unique_spec, int):
            if unique_spec <= 0:
                return [base_value] * count
            values = [self._generate_value(field) for _ in range(unique_spec)]
            return [values[i % unique_spec] for i in range(count)]

        if isinstance(unique_spec, list):
            vals = []
            for group in unique_spec:
                times = group.get("times", 1)
                c = group.get("count", 1)
                group_vals = [self._generate_value(field) for _ in range(c)]
                for val in group_vals:
                    vals.extend([val] * times)
            if len(vals) < count:
                vals.extend([vals[-1]] * (count - len(vals)))
            elif len(vals) > count:
                vals = vals[:count]
            return vals

        # Fallback: no uniqueness
        return [base_value] * count

    def generate_address_file(
        self,
        template_path: str,
        count: int,
        version_name: str,
        test_case_id: str,
        unique_flags: dict,
        all_rows_identical: bool = False,
    ) -> Path:
        df = pd.read_csv(template_path, sep="\t", header=None)
        template_row = df.iloc[0]

        base_values = {
            field: template_row[self.field_map[field]]
            for field in unique_flags
            if field in self.field_map
        }

        field_values = {}
        for field in self.field_map:
            spec = unique_flags.get(field, False)
            base = base_values.get(field, "")
            field_values[field] = self._prepare_unique_values(field, base, spec, count)

        field_values["version_id"] = [version_name] * count

        # Columns where version_name should also be inserted
        version_columns = [28, 29, 32]

        rows = []
        for i in range(count):
            new_row = template_row.copy()
            for field, col_index in self.field_map.items():
                value = (
                    field_values[field][0]
                    if all_rows_identical
                    else field_values[field][i]
                )
                new_row[col_index] = value

            for col in version_columns:
                new_row[col] = version_name

            rows.append(new_row)

        output_df = pd.DataFrame(rows)
        suffix = self._generate_suffix()
        filename = f"{version_name}_{test_case_id}_{suffix}.csv"
        path = self.output_dir / filename
        output_df.to_csv(path, sep="\t", index=False, header=False)

        return path

    def generate_bct(
        self, template_path: str, entries: list[dict], test_case_id: str
    ) -> Path:
        df = pd.read_excel(template_path)

        # Map Excel column headers to index
        field_map = {col: idx for idx, col in enumerate(df.columns)}

        # JSON key -> Excel column name
        excel_column_map = {
            "filename": "Event/File Name",
            "version_name": "Version Name",
            "version_id": "Version ID",
            "quantity": "Quantity",
            "actual_qty": "Actual Qty",
            "weight": "Weight",
        }

        new_df = pd.DataFrame()

        for entry in entries:
            row = df.iloc[[0]].copy()
            for field, value in entry.items():
                col_name = excel_column_map.get(field)
                if col_name and col_name in field_map:
                    row.iat[0, field_map[col_name]] = str(value)
            new_df = pd.concat([new_df, row], ignore_index=True)

        filename = f"bct_{entries[0]['version_name']}_{test_case_id}_{self._generate_suffix()}.xlsx"
        output_path = self.output_dir / filename
        new_df.to_excel(output_path, index=False)

        return output_path
