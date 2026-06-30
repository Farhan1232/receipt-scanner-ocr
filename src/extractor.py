"""Extract the three target fields from raw OCR text.

Target fields (PRD section 3):
    - vendor_name   : the business name printed at the top of the receipt
    - date          : the purchase date, normalized to YYYY-MM-DD
    - total_amount  : the figure on the line labeled "TOTAL", as a plain
                      number with two decimals and no currency symbol

Design rule (PRD section 4): if a field cannot be read with reasonable
confidence, the extractor returns ``None`` so the caller leaves the cell blank
and flags the receipt. We never fill a field with a guess.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

from dateutil import parser as date_parser

# --- Vendor ----------------------------------------------------------------
# Lines near the top that are clearly NOT the business name (address, phone,
# receipt metadata) are skipped when guessing the vendor.
_VENDOR_SKIP_HINTS = (
    "receipt", "invoice", "tel", "phone", "fax", "www", "http", "@",
    "date", "subtotal", "total", "tax", "cash", "change",
    "street", "st.", "ave", "avenue", "road", "rd.", "suite", "floor", "blvd",
)

# --- Date ------------------------------------------------------------------
# Broad patterns that capture the common printed date layouts. Whatever is
# captured is then normalized by python-dateutil, so we do not need a pattern
# for every possible style — just enough to locate the date token on the line.
_DATE_TOKEN_PATTERNS = [
    r"\d{4}[/-]\d{1,2}[/-]\d{1,2}",          # 2023-05-12 / 2023/05/12
    r"\d{1,2}[/-][A-Za-z]{3,9}[/-]\d{2,4}",  # 12-May-2023 / 12/May/2023
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}",        # 05/12/2023 / 12-05-2023
    r"[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{2,4}",  # May 12, 2023
    r"\d{1,2}\s+[A-Za-z]{3,9}\.?\s+\d{2,4}",    # 12 May 2023
]
_DATE_TOKEN_RE = re.compile("|".join(f"({p})" for p in _DATE_TOKEN_PATTERNS))

# --- Total -----------------------------------------------------------------
# A currency-style number, with optional symbol, e.g. "$19.57" or "1,234.00".
_AMOUNT_RE = re.compile(r"[$€£]?\s*(\d{1,3}(?:[,\s]\d{3})*\.\d{2}|\d+\.\d{2})")

# Marks the grand-total line. "subtotal" is deliberately excluded so we never
# pick up the wrong figure.
_TOTAL_RE = re.compile(r"\btotal\b", re.IGNORECASE)
_SUBTOTAL_RE = re.compile(r"sub[\s-]*total", re.IGNORECASE)


@dataclass
class ExtractionResult:
    """Holds the extracted fields and reports which ones are missing."""

    vendor_name: str | None
    date: str | None
    total_amount: str | None

    @property
    def missing_fields(self) -> list[str]:
        """Names of the fields that could not be read, in column order."""
        missing = []
        if not self.vendor_name:
            missing.append("vendor_name")
        if not self.date:
            missing.append("date")
        if not self.total_amount:
            missing.append("total_amount")
        return missing

    @property
    def is_complete(self) -> bool:
        return not self.missing_fields


def _clean_lines(text: str) -> list[str]:
    """Split OCR text into trimmed, non-empty lines."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def extract_vendor(lines: list[str]) -> str | None:
    """Return the business name from the top of the receipt.

    Heuristic: the first line in the top region that reads like a name — it
    has letters, is not dominated by digits, and is not an address/phone/meta
    line. Returns None if nothing suitable is found.
    """
    for line in lines[:6]:
        lowered = line.lower()
        if any(hint in lowered for hint in _VENDOR_SKIP_HINTS):
            continue
        letters = sum(char.isalpha() for char in line)
        digits = sum(char.isdigit() for char in line)
        if letters >= 3 and letters >= digits:
            return line
    return None


def extract_date(text: str) -> str | None:
    """Find a date in the text and normalize it to YYYY-MM-DD.

    Locates the first date-looking token, then uses python-dateutil to parse
    it regardless of the original format. Returns None if no token is found or
    it cannot be parsed into a real date.
    """
    for match in _DATE_TOKEN_RE.finditer(text):
        token = match.group(0).strip()
        try:
            # dayfirst=False keeps US-style MM/DD/YYYY (e.g. 05/12/2023 -> May 12).
            parsed = date_parser.parse(token, dayfirst=False, fuzzy=False)
            return parsed.strftime("%Y-%m-%d")
        except (ValueError, OverflowError):
            continue
    return None


def _normalize_amount(raw: str) -> str | None:
    """Convert a matched amount string to a plain 2-decimal number string.

    "$19.57" -> "19.57", "1,234.00" -> "1234.00". Returns None if it cannot be
    parsed as a number.
    """
    cleaned = raw.replace(",", "").replace(" ", "").lstrip("$€£")
    try:
        return f"{float(cleaned):.2f}"
    except ValueError:
        return None


def extract_total(lines: list[str]) -> str | None:
    """Return the total amount taken strictly from the line labeled "TOTAL".

    Per the PRD, the total is the figure on the "TOTAL" line. We do not fall
    back to "the biggest number on the receipt", because that would be a guess
    — and the spec requires unreadable fields to be left blank instead.
    """
    candidates: list[str] = []
    for line in lines:
        if _SUBTOTAL_RE.search(line):
            continue
        if _TOTAL_RE.search(line):
            amount_match = _AMOUNT_RE.search(line)
            if amount_match:
                normalized = _normalize_amount(amount_match.group(1))
                if normalized is not None:
                    candidates.append(normalized)

    if not candidates:
        return None
    # If "TOTAL" appears more than once, the grand total is the largest value.
    return max(candidates, key=float)


def extract_fields(text: str) -> ExtractionResult:
    """Run all field extractors against the raw OCR text for one receipt."""
    lines = _clean_lines(text)
    return ExtractionResult(
        vendor_name=extract_vendor(lines),
        date=extract_date(text),
        total_amount=extract_total(lines),
    )
