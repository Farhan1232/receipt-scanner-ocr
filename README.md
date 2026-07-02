# Receipt Scanner — Python OCR Extraction Tool

A command-line tool that reads receipt images (PNG/JPG) from a folder and
extracts three fields from each receipt:

- **Vendor Name**
- **Purchase Date** (normalized to `YYYY-MM-DD`)
- **Total Amount** (plain number, two decimals, no currency symbol)

By default it reads the sample receipts bundled in **`assets/data/`**, so you
can run it with no arguments; you can also point it at any other folder of
receipt images.

It writes one row per receipt to **`receipt_summary.csv`** and records any
receipt with an unreadable field in **`flagged_log.txt`** for manual review.

The tool runs **completely offline** using the open-source **Tesseract** OCR
engine. No paid APIs, cloud services, or internet connection are required.

---

## How it works

```
folder of images  →  OCR (Tesseract)  →  field extraction  →  receipt_summary.csv
                                                           └→  flagged_log.txt
```

1. Reads every `.png` / `.jpg` / `.jpeg` file in the folder you pass on the
   command line.
2. Runs OCR on each image to get its raw text (with light preprocessing —
   grayscale + auto-contrast — to improve accuracy).
3. Extracts the vendor name (top of receipt), the date (any format → `YYYY-MM-DD`),
   and the total (the figure on the `TOTAL` line).
4. If a field cannot be read confidently, the cell is **left blank** (never
   guessed), the receipt is marked **`flagged`**, and it is listed in the log.

---

## Project structure

```
receipt_scanner_delivery/
├── assets/
│   └── data/                 # default input folder (read when no path is given)
│       ├── receipt_01.png
│       ├── receipt_02.png
│       ├── ...
│       └── receipt_10.png
├── src/
│   ├── main.py          # command-line entry point
│   ├── config.py        # constants (columns, file types, output names, default folder)
│   ├── ocr_engine.py    # image → text (Tesseract); swappable
│   ├── extractor.py     # text → {vendor, date, total}
│   └── writer.py        # results → CSV + flagged log
├── requirements.txt
├── README.md
└── output/
    ├── receipt_summary.csv   # sample output from the bundled test images
    └── flagged_log.txt       # sample log from the bundled test images
```

---

## Setup

### 1. Install the Tesseract OCR engine

Tesseract is a system program (not a Python package), so install it first.

| Platform | Command |
|----------|---------|
| Ubuntu / Debian | `sudo apt-get install tesseract-ocr` |
| macOS (Homebrew) | `brew install tesseract` |
| Windows | Download the installer from <https://github.com/UB-Mannheim/tesseract/wiki> and add it to your PATH |

Verify the install:

```bash
tesseract --version
```

### 2. Install the Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## How to run

From the project root (`receipt_scanner_delivery/`):

### Default — use the bundled `assets/data` images

Run with **no arguments** and the tool reads every image in `assets/data/`:

```bash
python src/main.py
```

### Custom — point it at your own folder

To scan a different folder, pass its path as the single argument. This is
also where you drop **new** receipt images to extract details from — either
add them to `assets/data/` (and run with no arguments) or keep them in their
own folder and pass that path:

```bash
python src/main.py /path/to/receipt/images
```

The tool prints a short progress summary and writes two files into the
**current working directory**:

- `receipt_summary.csv`
- `flagged_log.txt`

(If these files already exist, they are overwritten.)

> **Tip:** to make the output files land in the `output/` folder, run from
> inside it, e.g. `cd output && python ../src/main.py` (reads `../assets/data`).

---

## Output format

**`receipt_summary.csv`** — exact headers `filename,vendor_name,date,total_amount,status`:

```csv
filename,vendor_name,date,total_amount,status
receipt_01.png,Brightleaf Grocer,2023-05-12,19.57,ok
receipt_03.png,Vance & Cobb Hardware,,20.96,flagged
receipt_10.png,Foxglove General Store,2025-02-27,,flagged
```

- `status` is `ok` when all three fields were read, otherwise `flagged`.
- Unreadable fields are left blank.

**`flagged_log.txt`** — every flagged receipt and the specific field(s) missing:

```
2 flagged receipt(s) need manual review:

receipt_03.png: could not read date
receipt_10.png: could not read total_amount
```

---

## Notes

- **Accuracy & flagging.** Clean, typed receipts read very reliably. Receipts
  that are skewed, faded, or have overprinted text may have a field that
  cannot be read with confidence — by design, the tool leaves that field blank
  and flags the receipt rather than guessing. In the provided 10-image test
  set, 8 read fully and 2 are flagged for this reason.
- **Tesseract location.** If Tesseract is installed but not on your PATH, set
  the `TESSERACT_CMD` environment variable to the full path of the `tesseract`
  executable before running.
- **Swapping OCR engines.** All OCR lives in `src/ocr_engine.py`. To use a
  different offline engine (e.g. EasyOCR), replace the `image_to_text`
  function there; the rest of the tool stays the same.
