import io
import zipfile

import pandas as pd
import pytest

from security import (
    MAX_UPLOAD_BYTES,
    validate_dataframe_size,
    validate_file_content,
    validate_upload,
)


def test_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported"):
        validate_upload("payload.exe", b"not executable")


def test_rejects_empty_and_oversized_files():
    with pytest.raises(ValueError, match="empty"):
        validate_upload("empty.csv", b"")
    with pytest.raises(ValueError, match="70 MB"):
        validate_upload("large.csv", b"x" * (MAX_UPLOAD_BYTES + 1))


def test_accepts_small_csv_and_content_validation():
    raw = b"name,value\nA,1\n"
    validate_upload("data.csv", raw)
    validate_file_content("data.csv", raw)


def test_rejects_csv_null_bytes():
    with pytest.raises(ValueError, match="null bytes"):
        validate_file_content("bad.csv", b"name,value\nA,\x00B")


def test_rejects_csv_over_column_limit():
    raw = (",".join(f"c{i}" for i in range(501)) + "\n").encode()
    with pytest.raises(ValueError, match="500-column"):
        validate_file_content("wide.csv", raw)


def test_rejects_invalid_xlsx_zip():
    with pytest.raises(ValueError, match="damaged"):
        validate_upload("broken.xlsx", b"not a zip file")


def test_rejects_invalid_xls_signature():
    with pytest.raises(ValueError, match="signature"):
        validate_file_content("fake.xls", b"not an Excel file")


def test_rejects_deeply_nested_json():
    raw = ("[" * 65 + "0" + "]" * 65).encode()
    with pytest.raises(ValueError, match="64-level"):
        validate_file_content("deep.json", raw)


def test_rejects_invalid_json():
    with pytest.raises(ValueError, match="JSON structure"):
        validate_file_content("broken.json", b'{"x":')


def test_rejects_dataframe_over_column_limit():
    df = pd.DataFrame([[1] * 501])
    with pytest.raises(ValueError, match="500-column"):
        validate_dataframe_size(df)


def test_rejects_empty_dataframe():
    with pytest.raises(ValueError, match="no usable data"):
        validate_dataframe_size(pd.DataFrame())
