import pandas as pd
import pytest
from security import validate_dataframe_size, validate_upload

def test_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Unsupported"):
        validate_upload("payload.exe", b"not executable")

def test_rejects_empty_and_oversized_files():
    with pytest.raises(ValueError, match="empty"):
        validate_upload("empty.csv", b"")
    with pytest.raises(ValueError, match="25 MB"):
        validate_upload("large.csv", b"x" * (25 * 1024 * 1024 + 1))

def test_accepts_small_csv():
    validate_upload("data.csv", b"name,value\nA,1\n")

def test_rejects_invalid_xlsx_zip():
    with pytest.raises(ValueError, match="damaged"):
        validate_upload("broken.xlsx", b"not a zip file")

def test_rejects_dataframe_over_column_limit():
    df = pd.DataFrame([[1] * 501])
    with pytest.raises(ValueError, match="500-column"):
        validate_dataframe_size(df)

def test_rejects_empty_dataframe():
    with pytest.raises(ValueError, match="no usable data"):
        validate_dataframe_size(pd.DataFrame())
