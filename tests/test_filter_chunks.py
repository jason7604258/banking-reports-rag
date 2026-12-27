"""Check the two behaviours a reader sees when filtering passages."""

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from filter_chunks import print_filtered_chunks


class FilterChunksTests(unittest.TestCase):
    def setUp(self):
        # Write small sample passages so this test can run without downloading the reports.
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "chunks.jsonl"
        # Both years are present, but only 2025 has a Chase UK passage.
        records = [
            {"report_year": 2025, "entity_scope": "Chase_UK", "passage_id": "uk-bank",
             "pdf_page_number": 57, "chunk_text": "Sample UK banking passage."},
            {"report_year": 2025, "entity_scope": "ICB", "passage_id": "icb-platform",
             "pdf_page_number": 57, "chunk_text": "Sample international platform passage."},
            {"report_year": 2024, "entity_scope": "ICB", "passage_id": "icb-2024",
             "pdf_page_number": 40, "chunk_text": "Earlier international passage."},
        ]
        with self.path.open("w", encoding="utf-8") as file:
            for record in records:
                print(json.dumps(record), file=file)

    def test_2025_prints_only_the_chase_uk_passage_and_page(self):
        # Capture the lines a user would see in the terminal, then compare them with the expected lines.
        output = StringIO()
        with redirect_stdout(output):
            print_filtered_chunks(self.path, 2025, "Chase_UK")

        self.assertEqual(output.getvalue().splitlines(), [
            "uk-bank 57",
            "Sample UK banking passage.",
        ])

    def test_2024_prints_one_no_match_message(self):
        # One passage matches the year and a different one matches the scope. Neither matches both.
        output = StringIO()
        with redirect_stdout(output):
            print_filtered_chunks(self.path, 2024, "Chase_UK")

        self.assertEqual(output.getvalue().splitlines(), [
            "No chunks found for Chase_UK in 2024.",
        ])


if __name__ == "__main__":
    unittest.main()
