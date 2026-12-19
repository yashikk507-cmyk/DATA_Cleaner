import io
import zipfile

import pandas as pd
import pytest

from security import (
    MAX_UPLOAD_BYTES,
    MAX_CSV_COLUMNS,
    validate_dataframe_size,
    validate_file_content,
    validate_upload,
    safe_export_dataframe,
)


def test_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported"):
        validate_upload("payload.exe", b"not executable")


def test_rejects_empty_and_oversized_files():
    with pytest.raises(ValueError, match="empty"):
        validate_upload("empty.csv", b"")
    with pytest.raises(ValueError, match="25 MB"):
        validate_upload("large.csv", b"x" * (MAX_UPLOAD_BYTES + 1))


def test_accepts_small_csv_and_content_validation():
    raw = b"name,value\nA,1\n"
    validate_upload("data.csv", raw)
    validate_file_content("data.csv", raw)


def test_rejects_malformed_csv_quoting():
    raw = b'name,value\n"unterminated,1\n'
    with pytest.raises(ValueError, match="CSV structure is invalid"):
        validate_file_content("malformed.csv", raw)


def test_rejects_csv_null_bytes():
    with pytest.raises(ValueError, match="null bytes"):
        validate_file_content("bad.csv", b"name,value\nA,\x00B")


def test_rejects_csv_over_column_limit():
    raw = (",".join(f"c{i}" for i in range(201)) + "\n").encode()
    with pytest.raises(ValueError, match="200-column"):
        validate_file_content("wide.csv", raw)


def test_rejects_invalid_xlsx_zip():
    with pytest.raises(ValueError, match="damaged"):
        validate_upload("broken.xlsx", b"not a zip file")


def test_rejects_invalid_xls_signature():
    with pytest.raises(ValueError, match="signature"):
        validate_file_content("fake.xls", b"not an Excel file")


def test_rejects_deeply_nested_json():
    raw = ("[" * 33 + "0" + "]" * 33).encode()
    with pytest.raises(ValueError, match="32-level"):
        validate_file_content("deep.json", raw)


def test_rejects_invalid_json():
    with pytest.raises(ValueError, match="JSON structure"):
        validate_file_content("broken.json", b'{"x":')


def test_rejects_dataframe_over_column_limit():
    df = pd.DataFrame([[1] * (MAX_CSV_COLUMNS + 1)])
    with pytest.raises(ValueError, match="200-column"):
        validate_dataframe_size(df)


def test_rejects_empty_dataframe():
    with pytest.raises(ValueError, match="no usable data"):
        validate_dataframe_size(pd.DataFrame())

def test_neutralises_spreadsheet_formula_injection():
    source = pd.DataFrame({
        "user_text": ["=1+1", "  @SUM(A1:A2)", "+cmd", "-not-a-number", "ordinary"],
        "numeric": [1, 2, 3, 4, 5],
    })
    safe = safe_export_dataframe(source)
    assert safe["user_text"].tolist() == [
        "'=1+1", "'  @SUM(A1:A2)", "'+cmd", "'-not-a-number", "ordinary"
    ]
    assert safe["numeric"].tolist() == [1, 2, 3, 4, 5]
    assert source.iloc[0, 0] == "=1+1"
    header_payload = pd.DataFrame([[1]], columns=["=HYPERLINK('https://bad.example')"])
    assert safe_export_dataframe(header_payload).columns[0].startswith("'=")

def test_sanitises_tab_and_carriage_return_prefixes():
    source = pd.DataFrame({"text": ["\t=1+1", "\r@SUM(A1:A2)", " safe"]})
    result = safe_export_dataframe(source)
    assert result["text"].iloc[0].startswith("'\t")
    assert result["text"].iloc[1].startswith("'\r")
    assert result["text"].iloc[2] == " safe"


def test_sanitises_formula_like_categorical_text():
    source = pd.DataFrame({"category_text": pd.Series(["=2+2", "\ttext"], dtype="category")})
    result = safe_export_dataframe(source)
    assert result["category_text"].tolist() == ["'=2+2", "'\ttext"]



def _minimal_xlsx(entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in entries:
            archive.writestr(name, "<workbook/>")
    return output.getvalue()


def test_rejects_xlsx_parent_directory_traversal():
    raw = _minimal_xlsx(["[Content_Types].xml", "xl/workbook.xml", "../outside.xml"])
    with pytest.raises(ValueError, match="unsafe archive path"):
        validate_upload("book.xlsx", raw)


def test_rejects_xlsx_windows_path_separator():
    raw = _minimal_xlsx(["[Content_Types].xml", "xl/workbook.xml", r"xl\\..\\outside.xml"])
    with pytest.raises(ValueError, match="unsafe archive path"):
        validate_upload("book.xlsx", raw)


def test_rejects_xlsx_windows_drive_prefix():
    raw = _minimal_xlsx(["[Content_Types].xml", "xl/workbook.xml", "C:/outside.xml"])
    with pytest.raises(ValueError, match="unsafe archive path"):
        validate_upload("book.xlsx", raw)
