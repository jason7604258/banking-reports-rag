"""Compare default text extraction on one audited page of the 2025 report.

Install requirements-compare.txt, then run python scripts/compare_page_54.py.
Only local review files are written. No text is cleaned or added to the index.
"""

import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re

from pypdf import PdfReader

PROJECT = Path(__file__).resolve().parents[1]
PDF_PAGE = 54  # Printed page 52. Both libraries use zero-based page indexes.


def inspect_text(text):
    # Collapse whitespace for these checks only. Keep the original text unchanged.
    line = " ".join(text.split())
    return {
        "characters": len(text),
        "plus_four_cagr": text.count("+4% CAGR"),
        "joined_years": text.count("202520242019"),
        "unbroken_phrase": "digital engagement" in text,
        "title_in_sentence": "all Consumer & Community Banking" in line,
        "customer_pair": "Customer relationships grew by 3% (to 94 million total)" in line,
        # Match the split word with either a regular hyphen or a soft hyphen.
        "digital_pair": bool(re.search(r"digital engage\s*[-\u00ad]?\s*ment by 5% \(to 75 million\)", line)),
    }


def chart_rates(blocks):
    # These six rectangles apply ONLY to this page. Use the top left of each
    # text block to group the heading and CAGR within the same chart.
    rates = {}
    for top, bottom in [(450, 590), (590, 720)]:
        for left, right in [(0, 195), (195, 365), (365, 576)]:
            cell = [b for b in blocks if left <= b[0] < right and top <= b[1] < bottom]
            labels = [b[4].splitlines()[0].strip() for b in cell if b[1] < top + 25]
            values = [b[4].strip() for b in cell if b[4].strip().endswith("% CAGR")]
            if len(labels) != 1 or len(values) != 1 or labels[0] in rates:
                raise ValueError(f"Check chart at x={left}, y={top} against the PDF")
            rates[labels[0]] = values[0]
    return rates


def compare(root=PROJECT, output=None):
    import pymupdf  # Optional for this experiment. The main pipeline still uses pypdf.

    manifest = json.loads((root / "data/source_manifest.json").read_text(encoding="utf-8"))
    source = next(s for s in manifest["sources"] if s["document_id"] == "jpmc_annual_report_2025")
    path = root / source["local_path"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != source["sha256"]:
        raise ValueError("The report differs from the reviewed PDF. Check the layout first.")

    # Compare both default outputs before applying any page-specific rules.
    index = PDF_PAGE - 1
    pypdf_text = PdfReader(path).pages[index].extract_text()
    with pymupdf.open(str(path)) as document:
        page = document[index]
        pymupdf_text = page.get_text("text", sort=False)
        rates = chart_rates(page.get_text("blocks"))

    results = {
        "document_id": source["document_id"], "pdf_page_number": PDF_PAGE,
        "printed_page_label": "52", "sha256": digest,
        "versions": {name: version(name) for name in ("pypdf", "PyMuPDF")},
        "pypdf": inspect_text(pypdf_text),
        "pymupdf": inspect_text(pymupdf_text),
        "page_specific_chart_check": rates,
    }
    folder = output or root / "artifacts/reviews"
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in (("pypdf", pypdf_text), ("pymupdf", pymupdf_text)):
        (folder / f"2025-p54-{name}.txt").write_bytes(text.encode("utf-8"))
    summary = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    (folder / "2025-p54-metrics.json").write_text(summary, encoding="utf-8")
    return results


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
