"""Extract two report pages and verify them against the full page export."""

import hashlib
import json
from pathlib import Path

from pypdf import PdfReader


PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Each report year maps to a one-based PDF page number.
SAMPLE_PAGES = {2024: 62, 2025: 57}


def extract_page_text(reader, page_number):
    # Reject page 0 because Python would silently read the last page at index -1.
    if not 1 <= page_number <= len(reader.pages):
        raise ValueError(f"PDF page {page_number} is out of range")

    page = reader.pages[page_number - 1]
    return page.extract_text()


def read_saved_pages(path):
    # Read one line at a time and keep only the two pages we want to check.
    saved = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            page = json.loads(line)
            year = page["report_year"]
            if year in SAMPLE_PAGES and page["pdf_page_number"] == SAMPLE_PAGES[year]:
                if year in saved:
                    raise ValueError(f"Duplicate sample page for {year} in {path}")
                saved[year] = page
    return saved


def main(root=PROJECT_ROOT):
    manifest = json.loads((root / "data/source_manifest.json").read_text(encoding="utf-8"))
    sources = {source["report_year"]: source for source in manifest["sources"]}
    processed = root / "data/processed"
    saved = read_saved_pages(processed / "pages.jsonl")
    samples = []

    for year, page_number in SAMPLE_PAGES.items():
        if year not in sources or year not in saved:
            raise ValueError(f"Missing source or saved page for {year}, PDF page {page_number}")

        source = sources[year]
        pdf_path = root / source["local_path"]
        digest = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        if digest != source["sha256"]:
            raise ValueError(f"PDF differs from the source manifest: {pdf_path}")

        reader = PdfReader(pdf_path)
        text = extract_page_text(reader, page_number)
        sample = {
            "document_id": source["document_id"],
            "report_year": year,
            "source_url": source["source_url"],
            "document_sha256": digest,
            "pdf_page_number": page_number,
            "pdf_page_index": page_number - 1,
            "text": text,
        }

        # Compare every field, including the original spaces and line breaks.
        for field, value in sample.items():
            if saved[year][field] != value:
                raise ValueError(f"{year} PDF page {page_number}: {field} differs from pages.jsonl")
        samples.append(sample)
        print(f"{year} PDF page {page_number}: {len(text)} characters, exact match")

    # Write only after both checks pass. Each line is a complete JSON object.
    output = processed / "page_samples.jsonl"
    with output.open("w", encoding="utf-8") as file:
        for sample in samples:
            file.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(f"Saved {len(samples)} pages to {output.name}")


if __name__ == "__main__":
    main()
