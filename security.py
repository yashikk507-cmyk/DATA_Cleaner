"""Defensive validation for user-uploaded tabular files."""
from __future__ import annotations
import io
import zipfile
from pathlib import PurePosixPath

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_UNCOMPRESSED_XLSX_BYTES = 200 * 1024 * 1024
MAX_XLSX_MEMBERS = 2000
MAX_COMPRESSION_RATIO = 100
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json"}

def validate_upload(filename: str, raw: bytes) -> None:
    suffix = PurePosixPath(str(filename)).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload CSV, XLSX, XLS, or JSON.")
    if not isinstance(raw, bytes) or not raw:
        raise ValueError("The uploaded file is empty or invalid.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("File is too large. Maximum upload size is 25 MB.")
    if suffix == ".xlsx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                members = archive.infolist()
                if len(members) > MAX_XLSX_MEMBERS:
                    raise ValueError("Excel workbook contains too many embedded files.")
                expanded = 0
                for member in members:
                    path = PurePosixPath(member.filename)
                    if path.is_absolute() or ".." in path.parts:
                        raise ValueError("Excel workbook contains an unsafe archive path.")
                    expanded += member.file_size
                    if member.file_size and member.compress_size == 0:
                        raise ValueError("Excel workbook has an invalid compressed entry.")
                    if member.compress_size and member.file_size / member.compress_size > MAX_COMPRESSION_RATIO:
                        raise ValueError("Excel workbook compression ratio is unsafe.")
                if expanded > MAX_UNCOMPRESSED_XLSX_BYTES:
                    raise ValueError("Excel workbook expands beyond the 200 MB safety limit.")
                if "[Content_Types].xml" not in archive.namelist():
                    raise ValueError("The XLSX file is not a valid Excel workbook.")
        except zipfile.BadZipFile as exc:
            raise ValueError("The XLSX file is damaged or is not a valid workbook.") from exc

def validate_dataframe_size(df) -> None:
    if df.empty or df.shape[1] == 0:
        raise ValueError("This file has no usable data.")
    if len(df) > 500_000:
        raise ValueError("This dataset exceeds the 500,000-row processing limit.")
    if df.shape[1] > 500:
        raise ValueError("This dataset exceeds the 500-column processing limit.")
