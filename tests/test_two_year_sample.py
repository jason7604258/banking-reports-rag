"""Compare the original pilot and the additional group-level source passage."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("BANKING_REPORTS_ROOT", PROJECT))
sys.path.insert(0, str(PROJECT / "scripts"))
from keyword_search import search_chunks
from prepare_pilot_chunks import build


class TwoYearSample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        base = PROJECT / "data/pilot_passage_annotations.json"
        extra = PROJECT / "data/two_year_additions.json"
        cls.original = Path(temp.name) / "original/chunks.jsonl"
        cls.combined = Path(temp.name) / "combined/chunks.jsonl"
        build(ROOT, base, cls.original.parent)
        cls.summary = build(ROOT, base, cls.combined.parent, additions_path=extra)

        # Only the test reads the development questions, after both builds finish.
        questions = json.loads((PROJECT / "evaluation/dev_questions.json").read_text())["questions"]
        cls.questions = {q["question_id"]: q for q in questions}

    def test_scoped_demo_results_match_reviewed_passages_and_pages(self):
        evaluation = PROJECT / "evaluation"
        demo = json.loads((evaluation / "demo_priorities.json").read_text(encoding="utf-8"))
        evidence = json.loads((evaluation / "evidence_review.json").read_text(encoding="utf-8"))
        pages = {e["evidence_id"]: (e["document_id"], e["pdf_page_number"]) for e in evidence["evidence"]}
        self.assertCountEqual(demo["selected_question_ids"], demo["scoped_examples"].keys())
        for key, case in demo["scoped_examples"].items():
            with self.subTest(question=key):
                item = self.questions[key]
                (year,) = item["report_years"]
                hits = search_chunks(item["question"], self.combined, report_year=year,
                                     entity_scope=item["entity_scope"])
                self.assertTrue(hits)
                best = hits[0]
                self.assertEqual(best["passage_id"], case["expected_passage_id"])
                self.assertIn((best["document_id"], best["pdf_page_number"]),
                              [pages[e] for e in item["evidence_ids"]])

    def test_new_group_passage_has_both_reviewed_facts_and_pdf_reference(self):
        question = self.questions["DEV-006"]["question"]
        self.assertEqual(search_chunks(question, self.original, report_year=2024), [])
        hits = search_chunks(question, self.combined, report_year=2024)
        self.assertEqual(len(hits), 1)
        hit = hits[0]
        self.assertEqual(hit["passage_id"], "group-llm-suite")
        self.assertEqual(hit["entity_scope"], "group")
        self.assertEqual(hit["document_id"], "jpmc_annual_report_2024")
        self.assertEqual((hit["pdf_page_number"], hit["printed_page_label"]), (62, "60"))
        self.assertTrue(hit["page_url"].endswith("#page=62"))
        # Check the wording seen on the rendered PDF, independently of repeat extraction.
        text = hit["chunk_text"]
        self.assertIn("more than 200,000 of our colleagues around the world", text)
        self.assertIn("controlled environment that protects our customer and company data", text)
        self.assertIn("across the enterprise", text)

    def test_group_evidence_does_not_leak_into_uk_or_another_year(self):
        self.assertEqual(search_chunks("LLM Suite", self.combined, report_year=2024,
                                       entity_scope="Chase_UK"), [])
        self.assertEqual(search_chunks("LLM Suite", self.combined, report_year=2025), [])

    def test_uk_question_still_ranks_the_bank_first(self):
        for path in (self.original, self.combined):
            hits = search_chunks(self.questions["DEV-002"]["question"], path, report_year=2025)
            self.assertEqual(hits[0]["passage_id"], "chase-uk-bank-metrics")
            self.assertEqual(hits[0]["pdf_page_number"], 57)

    def test_six_original_passages_and_footnote_links_survive(self):
        self.assertEqual(self.summary["reviewed_pages"], 3)
        self.assertEqual(self.summary["chunks"], 7)
        old = [json.loads(line) for line in self.original.read_text().splitlines()]
        new = [json.loads(line) for line in self.combined.read_text().splitlines()]
        self.assertEqual([row["passage_id"] for row in old], [row["passage_id"] for row in new[:6]])
        # IDs include the corpus version, so compare links using the new IDs.
        by_id = {row["passage_id"]: row for row in new}
        for row in old:
            current = by_id[row["passage_id"]]
            self.assertEqual(current["chunk_text"], row["chunk_text"])
            self.assertEqual(current["linked_chunk_ids"],
                             [by_id[key]["chunk_id"] for key in row["linked_passage_ids"]])


if __name__ == "__main__":
    unittest.main()
