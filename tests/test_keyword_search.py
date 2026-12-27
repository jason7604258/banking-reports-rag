"""Check keyword matches, source references, and empty results."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from keyword_search import search_chunks


class KeywordSearchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "chunks.jsonl"
        samples = [
            ("old", 2024, "Chase_UK", 4, "Bank customers in the U.K."),
            ("fund", 2025, "Investing", 8, "Fund customers bought shares."),
            ("bank", 2025, "Chase_UK", 9, "Bank customers in the U.K."),
        ]
        with self.path.open("w", encoding="utf-8") as file:
            for name, year, scope, page, text in samples:
                record = {
                    "chunk_id": name, "passage_id": name, "document_id": f"report-{year}",
                    "report_year": year, "entity_scope": scope, "pdf_page_number": page,
                    "printed_page_label": str(page - 2), "chunk_text": text,
                    "source_url": f"https://example.org/report-{year}.pdf",
                }
                print(json.dumps(record), file=file)

    def test_ranks_within_year_and_returns_source_page(self):
        # In 2025, bank shares both query words and fund shares only "customers".
        # The older bank passage shares both words too, so it checks the year filter.
        hits = search_chunks("UK customers", self.path, report_year=2025)
        self.assertEqual([hit["passage_id"] for hit in hits], ["bank", "fund"])
        self.assertEqual(hits[0]["matched_words"], ["customers", "uk"])
        # The report prints page 7 on the page the PDF viewer calls page 9.
        self.assertEqual(hits[0]["printed_page_label"], "7")
        self.assertEqual(hits[0]["page_url"], "https://example.org/report-2025.pdf#page=9")

    def test_empty_query_returns_no_results(self):
        for question in ("", "  ", "What is the?"):
            with self.subTest(question=question):
                self.assertEqual(search_chunks(question, self.path, report_year=2025), [])

    def test_no_match_within_requested_scope(self):
        # "submarines" is absent everywhere. "shares" appears only in the excluded fund passage.
        for question in ("submarines", "shares"):
            with self.subTest(question=question):
                hits = search_chunks(question, self.path, report_year=2025, entity_scope="Chase_UK")
                self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
