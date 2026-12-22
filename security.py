"""Layered validation for uploaded tabular files."""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import PurePosixPath

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_UNCOMPRESSED_XLSX_BYTES = 100 * 1024 * 1024
MAX_XLSX_MEMBERS = 1000
MAX_COMPRESSION_RATIO = 50
MAX_CSV_COLUMNS = 200
MAX_CSV_ROWS = 100_000
MAX_JSON_DEPTH = 32
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json"}


def validate_upload(filename: str, raw: bytes) -> None:
    """Layer 1: filename, size, and container-level validation."""
    suffix = PurePosixPath(str(filename)).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type. Upload CSV, XLSX, XLS, or JSON.")
    if not isinstance(raw, bytes) or not raw:
        raise ValueError("The uploaded file is empty or invalid.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("File is too large. Maximum upload size is 25 MB.")

    if suffix == ".xlsx":
        _validate_xlsx_archive(raw)


def _validate_xlsx_archive(raw: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = archive.infolist()
            names = [item.filename for item in members]
            if len(members) > MAX_XLSX_MEMBERS:
                raise ValueError("Excel workbook contains too many embedded files.")
            if len(names) != len(set(names)):
                raise ValueError("Excel workbook contains duplicate archive entries.")
            expanded = 0
            for member in members:
                # ZIP names use forward slashes by convention. Reject alternate
                # separators, drive prefixes and NULs rather than letting another
                # layer interpret the same name differently (zip-slip defence).
                path = PurePosixPath(member.filename)
                first_part = path.parts[0] if path.parts else ""
                if (
                    not member.filename
                    or "\\" in member.filename
                    or "\x00" in member.filename
                    or path.is_absolute()
                    or ".." in path.parts
                    or ":" in first_part
                ):
                    raise ValueError("Excel workbook contains an unsafe archive path.")
                if (member.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Excel workbook contains an unsafe symbolic link.")
                if member.flag_bits & 0x1:
                    raise ValueError("Encrypted Excel workbooks are not supported.")
                expanded += member.file_size
                if member.file_size and member.compress_size == 0:
                    raise ValueError("Excel workbook has an invalid compressed entry.")
                if member.compress_size and member.file_size / member.compress_size > MAX_COMPRESSION_RATIO:
                    raise ValueError("Excel workbook compression ratio is unsafe.")
                if member.file_size > MAX_UNCOMPRESSED_XLSX_BYTES:
                    raise ValueError("An Excel workbook component exceeds the safety limit.")
            if expanded > MAX_UNCOMPRESSED_XLSX_BYTES:
                raise ValueError("Excel workbook expands beyond the 100 MB safety limit.")
            required = {"[Content_Types].xml", "xl/workbook.xml"}
            if not required.issubset(set(names)):
                raise ValueError("The XLSX file is not a valid Excel workbook.")
            # Reject DTD/entity declarations in XML parts before handing them to a parser.
            for name in names:
                if name.lower().endswith((".xml", ".rels")):
                    data = archive.read(name)
                    upper = data.upper()
                    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
                        raise ValueError("Excel workbook contains unsafe XML declarations.")
    except zipfile.BadZipFile as exc:
        raise ValueError("The XLSX file is damaged or is not a valid workbook.") from exc


def validate_file_content(filename: str, raw: bytes) -> None:
    """Layer 2: verify content matches the extension and bound parser complexity."""
    suffix = PurePosixPath(str(filename)).suffix.lower()
    if suffix == ".xlsx":
        if not raw.startswith(b"PK"):
            raise ValueError("The XLSX file signature is invalid.")
    elif suffix == ".xls":
        if not raw.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
            raise ValueError("The XLS file signature is invalid; upload a genuine Excel file.")
    elif suffix == ".csv":
        if b"\x00" in raw:
            raise ValueError("CSV contains null bytes and cannot be safely parsed.")
        _validate_csv_shape(raw)
    elif suffix == ".json":
        _validate_json_structure(raw)


def _validate_csv_shape(raw: bytes) -> None:
    text = None
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("CSV text encoding is not supported.")
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        for row_number, row in enumerate(reader, start=1):
            if len(row) > MAX_CSV_COLUMNS:
                raise ValueError("CSV exceeds the 200-column safety limit.")
            if row_number > MAX_CSV_ROWS + 1:
                raise ValueError("CSV exceeds the 100,000-row processing limit.")
    except csv.Error as exc:
        raise ValueError("CSV structure is invalid and cannot be safely parsed.") from exc


def _validate_json_structure(raw: bytes) -> None:
    try:
        text = raw.decode("utf-8-sig")
        # Track nesting outside quoted strings to reject pathological nesting
        # before invoking the JSON parser.
        depth = 0
        in_string = False
        escaped = False
        for char in text:
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char in "[{":
                depth += 1
                if depth > MAX_JSON_DEPTH:
                    raise ValueError("JSON nesting exceeds the 32-level safety limit.")
            elif char in "]}":
                depth -= 1
                if depth < 0:
                    raise ValueError("JSON structure is invalid.")
        parsed = json.loads(text)
        stack = [(parsed, 0)]
        nodes = 0
        while stack:
            item, level = stack.pop()
            nodes += 1
            if nodes > 1_000_000:
                raise ValueError("JSON contains too many values to process safely.")
            if isinstance(item, list):
                if level == 0 and len(item) > MAX_CSV_ROWS + 1:
                    raise ValueError("JSON exceeds the 100,000-row processing limit.")
                stack.extend((child, level + 1) for child in item)
            elif isinstance(item, dict):
                stack.extend((child, level + 1) for child in item.values())
    except UnicodeDecodeError as exc:
        raise ValueError("JSON must use UTF-8 encoding.") from exc
    except json.JSONDecodeError as exc:
        raise ValueError("JSON structure is invalid and cannot be safely parsed.") from exc



def safe_export_dataframe(df):
    """Neutralise spreadsheet formula-like text and headers before export."""
    safe = df.copy()
    safe.columns = [
        "'" + str(column)
        if str(column).startswith(("\t", "\r"))
        or str(column).lstrip().startswith(("=", "+", "-", "@"))
        else column
        for column in safe.columns
    ]

    def neutralise(value):
        if not isinstance(value, str):
            return value
        probe = value.lstrip(" \t\r\n\x00")
        if value.startswith(("\t", "\r")) or probe.startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    for column in safe.columns:
        # Map every column: pandas 3 infers plain text as the dedicated "str"
        # dtype, which is not covered by the older object/string checks.
        # neutralise leaves non-string values unchanged, preserving numeric data.
        safe[column] = safe[column].map(neutralise)
    return safe

def validate_dataframe_size(df) -> None:
    """Post-parse safety boundary for all supported formats."""
    if df.empty or df.shape[1] == 0:
        raise ValueError("This file has no usable data.")
    if len(df) > MAX_CSV_ROWS:
        raise ValueError("This dataset exceeds the 100,000-row processing limit.")
    if df.shape[1] > MAX_CSV_COLUMNS:
        raise ValueError("This dataset exceeds the 200-column processing limit.")
