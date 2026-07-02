"""OCR engine: convert a receipt image into raw text.

The PRD requires a free, open-source, fully offline OCR library. This module
uses Tesseract via the ``pytesseract`` wrapper. The OCR step is isolated here
so it can be replaced (for example with EasyOCR) without touching the field
extraction or output logic.

Basic image preprocessing (grayscale + auto-contrast) is applied first to
improve accuracy on photographed or faded receipts.
"""

from __future__ import annotations

import os

from PIL import Image, ImageOps
import pytesseract

from config import DEFAULT_PSM

# Allow the Tesseract binary location to be overridden via an environment
# variable. This is handy when Tesseract is installed somewhere that is not on
# the system PATH. On a normal install (apt/brew/Windows installer) the default
# "tesseract" command is found automatically and no variable is needed.
_TESSERACT_CMD = os.environ.get("TESSERACT_CMD")
if _TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = _TESSERACT_CMD


def tesseract_version() -> str | None:
    """Return the installed Tesseract version string, or None if unavailable.

    Used for a friendly preflight check: Tesseract is a system program that
    must be installed separately, so we detect a missing install up front and
    print clear instructions instead of failing on every image.
    """
    try:
        return str(pytesseract.get_tesseract_version())
    except Exception:  # noqa: BLE001 - any failure means "not usable"
        return None


def _preprocess(image: Image.Image) -> Image.Image:
    """Apply light, safe cleanup to improve OCR accuracy.

    Converts the image to grayscale and stretches its contrast. These steps
    are cheap and help with faded thermal-printer receipts without distorting
    clean ones.
    """
    grayscale = ImageOps.grayscale(image)
    return ImageOps.autocontrast(grayscale)


def image_to_text(image_path: str, psm: int = DEFAULT_PSM) -> str:
    """Read an image file and return the recognized text.

    Raises:
        FileNotFoundError: if the image path does not exist.
        OSError: if the file cannot be opened as an image.
        pytesseract.TesseractNotFoundError: if Tesseract is not installed.
    """
    with Image.open(image_path) as image:
        # Load eagerly so the file handle closes before OCR runs.
        image.load()
        processed = _preprocess(image)
        return pytesseract.image_to_string(processed, config=f"--psm {psm}")
