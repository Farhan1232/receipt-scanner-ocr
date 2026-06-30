"""Write results to the summary CSV and the flagged log file."""

from __future__ import annotations

import csv

from config import (
    CSV_COLUMNS,
    EMPTY_FIELD,
    STATUS_FLAGGED,
    STATUS_OK,
)
from extractor import ExtractionResult


def result_to_row(filename: str, result: ExtractionResult) -> dict:
    """Convert an ExtractionResult into a CSV row dict in the required format.

    Missing fields are written as empty cells and the row's status becomes
    "flagged"; a fully-read receipt is marked "ok".
    """
    status = STATUS_OK if result.is_complete else STATUS_FLAGGED
    return {
        "filename": filename,
        "vendor_name": result.vendor_name or EMPTY_FIELD,
        "date": result.date or EMPTY_FIELD,
        "total_amount": result.total_amount or EMPTY_FIELD,
        "status": status,
    }


def write_csv(rows: list[dict], csv_path: str) -> None:
    """Write all rows to the summary CSV (overwriting any previous file).

    ``newline=""`` plus the csv module ensures the file opens cleanly in any
    standard spreadsheet program, with quoting handled automatically for
    values that contain commas.
    """
    with open(csv_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def write_flagged_log(flagged: list[tuple[str, list[str]]], log_path: str) -> None:
    """Write the manual-review log.

    Args:
        flagged: list of (filename, missing_field_names) tuples.
        log_path: where to write the log (overwriting any previous file).
    """
    with open(log_path, "w", encoding="utf-8") as handle:
        if not flagged:
            handle.write("No receipts were flagged. "
                         "All fields were read successfully.\n")
            return

        handle.write(f"{len(flagged)} flagged receipt(s) "
                     f"need manual review:\n\n")
        for filename, missing in flagged:
            fields = ", ".join(missing)
            handle.write(f"{filename}: could not read {fields}\n")
