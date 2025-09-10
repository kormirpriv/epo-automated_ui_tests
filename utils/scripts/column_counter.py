def count_columns(file_path: str) -> int:
    field_delimiter = "\t"  # ASCII 009
    # field_delimiter = " "  # ASCII 032
    record_delimiter = "\r\n"  # ASCII 013 010

    with open(file_path, "r", encoding="utf-8", newline="") as f:
        content = f.read()

    # Record separation
    records = content.split(record_delimiter)

    # 1st not empty record
    first_record = next((r for r in records if r.strip()), "")

    if not first_record:
        raise ValueError("File does not conatin record")

    # Columns = no delimiters + 1
    columns = first_record.count(field_delimiter) + 1
    return columns


if __name__ == "__main__":
    # path = "C:/Users/MiroslawKordiak/Documents/EPO/pliki_testowe_epo/25MXD38_18286-31_COSTCO_Connections_TX.txt"
    path = "C:/Users/MiroslawKordiak/Documents/EPO/pliki_testowe_epo/24MXD04_TWC_36932_zip3_5prd.csv"
    print("Numer of columns:", count_columns(path))
