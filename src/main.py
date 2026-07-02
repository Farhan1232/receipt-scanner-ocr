#!/usr/bin/env python3
"""Receipt Scanner — command-line OCR extraction tool.

Reads every PNG/JPG receipt image in a given folder, runs offline OCR
(Tesseract), and extracts the vendor name, purchase date, and total amount.
Results are written to ``receipt_summary.csv``; any receipt with an
unreadable field is recorded in ``flagged_log.txt`` for manual review.

Usage:
    python src/main.py [path-to-folder-of-receipt-images]

If no folder is given, the tool reads the bundled sample receipts from
``assets/data``. Both output files are created in the current working
directory and overwrite any previous versions.
"""

from __future__ import annotations

import argparse
import os
import sys

# Allow running both as "python src/main.py" and from inside src/.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (  # noqa: E402
    CSV_FILENAME,
    DEFAULT_DATA_DIR,
    LOG_FILENAME,
    SUPPORTED_EXTENSIONS,
)
from ocr_engine import image_to_text, tesseract_version  # noqa: E402
from extractor import extract_fields, ExtractionResult  # noqa: E402
from writer import result_to_row, write_csv, write_flagged_log  # noqa: E402


def find_receipt_images(folder: str) -> list[str]:
    """Return sorted paths of all PNG/JPG images in the folder."""
    names = [
        name for name in os.listdir(folder)
        if name.lower().endswith(SUPPORTED_EXTENSIONS)
    ]
    return [os.path.join(folder, name) for name in sorted(names)]


def process_image(image_path: str):
    """OCR and extract one image.

    Returns a tuple ``(row, missing_fields)`` where ``missing_fields`` is a
    list of field names that could not be read (empty if the receipt is fully
    read). If OCR fails entirely, every field is treated as unreadable.
    """
    filename = os.path.basename(image_path)
    try:
        text = image_to_text(image_path)
    except Exception as exc:  # noqa: BLE001 - any failure should flag, not crash
        empty = ExtractionResult(None, None, None)
        row = result_to_row(filename, empty)
        return row, [f"OCR failed ({exc})"]

    result = extract_fields(text)
    row = result_to_row(filename, result)
    return row, result.missing_fields


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Parse command-line arguments: exactly one folder path is required."""
    parser = argparse.ArgumentParser(
        description="Extract vendor, date, and total from receipt images "
                    "and write receipt_summary.csv + flagged_log.txt.",
    )
    parser.add_argument(
        "folder",
        nargs="?",
        default=DEFAULT_DATA_DIR,
        help="Path to the folder containing PNG/JPG receipt images. "
             "Defaults to the bundled assets/data folder.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    folder = args.folder

    # Preflight: Tesseract is a system program installed separately from the
    # Python packages. Detect a missing install up front and explain how to fix
    # it, rather than reporting every receipt as "OCR failed".
    version = tesseract_version()
    if version is None:
        print(
            "Error: the Tesseract OCR engine was not found.\n"
            "It is a system program and must be installed separately:\n"
            "  Ubuntu/Debian: sudo apt-get install tesseract-ocr\n"
            "  macOS:         brew install tesseract\n"
            "  Windows:       https://github.com/UB-Mannheim/tesseract/wiki\n"
            "If it is installed but not on your PATH, set the TESSERACT_CMD "
            "environment variable to the full path of the tesseract executable.",
            file=sys.stderr,
        )
        return 1

    # PRD #14: a missing/invalid folder must produce a clear message, not a crash.
    if not os.path.isdir(folder):
        print(f"Error: folder not found: '{folder}'", file=sys.stderr)
        return 1

    images = find_receipt_images(folder)

    # PRD #15: an empty folder must be reported gracefully.
    if not images:
        print(f"No receipt images were found in '{folder}'. "
              f"Supported types: {', '.join(SUPPORTED_EXTENSIONS)}.")
        return 1

    rows: list[dict] = []
    flagged: list[tuple[str, list[str]]] = []

    print(f"Processing {len(images)} receipt image(s) from '{folder}'...")
    for image_path in images:
        row, missing = process_image(image_path)
        rows.append(row)
        if missing:
            flagged.append((row["filename"], missing))
            print(f"  {row['filename']}: flagged ({', '.join(missing)})")
        else:
            print(f"  {row['filename']}: ok")

    # PRD #17/#18: write outputs into the current working directory, overwriting.
    csv_path = os.path.join(os.getcwd(), CSV_FILENAME)
    log_path = os.path.join(os.getcwd(), LOG_FILENAME)
    write_csv(rows, csv_path)
    write_flagged_log(flagged, log_path)

    # PRD #16: print a short summary.
    print(f"\nDone. Processed {len(rows)} receipt(s); {len(flagged)} flagged.")
    print(f"Summary written to: {csv_path}")
    print(f"Flagged log written to: {log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
