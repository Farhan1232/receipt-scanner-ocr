"""Central configuration and constants for the receipt scanner.

Keeping these values in one place makes the tool easy to adjust without
hunting through the logic modules.
"""

import os

# Image file extensions the tool will attempt to read (PRD: PNG and JPG only).
SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg")

# Project root = the folder that contains src/ (this file lives in src/).
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Default folder of receipt images. If no folder is passed on the command
# line, the tool reads the bundled sample receipts from assets/data.
DEFAULT_DATA_DIR = os.path.join(PROJECT_ROOT, "assets", "data")

# Exact CSV column order required by the PRD. Do not change these header names.
CSV_COLUMNS = ["filename", "vendor_name", "date", "total_amount", "status"]

# Status values written to the "status" column.
STATUS_OK = "ok"
STATUS_FLAGGED = "flagged"

# Value written into a cell when a field could not be confidently extracted.
# The PRD requires the cell to be left empty rather than filled with a guess.
EMPTY_FIELD = ""

# Output file names (created in the current working directory at run time).
CSV_FILENAME = "receipt_summary.csv"
LOG_FILENAME = "flagged_log.txt"

# Tesseract page segmentation mode. 6 = "assume a single uniform block of
# text", which suits most receipts.
DEFAULT_PSM = 6
