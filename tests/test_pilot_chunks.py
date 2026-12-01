"""Regression checks for source provenance, scope separation and cross-page notes."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("BANKING_REPORTS_ROOT", PROJECT))
sys.path.insert(0, str(PROJECT / "scripts"))
from prepare_pilot_chunks import build, clean_text, source_span, word_chunks


class ChunkBoundaries(unittest.TestCase):
    def test_long_passage_coverage_and_limits(self):
        text = " ".join(f"word{i}" for i in range(427))
        chunks = word_chunks(text, 80, 15)
        covered = set()
        for chunk in chunks:
            self.assertLessEqual(len(chunk["chunk_text"].split()), 80)
            covered.update(range(chunk["word_start"], chunk["word_end"]))
        self.assertEqual(covered, set(range(427)))
        self.assertEqual(chunks[-1]["word_end"], 427)
        for a, b in zip(chunks, chunks[1:]):
            self.assertEqual(a["word_end"] - b["word_start"], 15)

    def test_invalid_overlap_and_empty_passage(self):
        with self.assertRaises(ValueError):
            word_chunks("text", 20, 20)
        self.assertEqual(word_chunks(""), [])

    def test_ambiguous_or_reversed_source_anchor_fails(self):
        with self.assertRaises(ValueError):
            source_span("start start end", "start", "end")
        with self.assertRaises(ValueError):
            source_span("end start", "start", "end")
        self.assertEqual(source_span("start\n  middle end", "start middle", "end"), (0, 18))

    def test_only_reviewed_typographic_repairs(self):
        text, changes = clean_text("digital busi -\nness; cloud-native; $35 billion; 2026", [{"from": "busi - ness", "to": "business"}])
        self.assertEqual(text, "digital business; cloud-native; $35 billion; 2026")
        self.assertEqual(len(changes), 1)


class ReviewedSourcePilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temporary.name) / "generated"
        cls.annotations = PROJECT / "data/pilot_passage_annotations.json"
        cls.summary = build(ROOT, cls.annotations, cls.output)
        cls.passages = {p["passage_id"]: p for line in (cls.output / "passages.jsonl").read_text().splitlines() if (p := json.loads(line))}
        cls.chunks = [json.loads(line) for line in (cls.output / "chunks.jsonl").read_text().splitlines()]

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_bank_and_investment_metrics_do_not_mix(self):
        bank = self.passages["chase-uk-bank-metrics"]
        investing = self.passages["personal-investing"]
        self.assertIn("2.8 million", bank["clean_text"])
        self.assertIn("$35 billion", bank["clean_text"])
        self.assertNotIn("280,000", bank["clean_text"])
        self.assertNotIn("$12.5 billion", bank["clean_text"])
        self.assertEqual(bank["entity_scope"], "Chase_UK")
        self.assertIn("280,000", investing["clean_text"])
        self.assertIn("$12.5 billion", investing["clean_text"])
        self.assertEqual(investing["entity_scope"], "JPM_Personal_Investing")

    def test_note10_links_across_pages_inside_same_letter(self):
        platform = self.passages["icb-platform"]
        note = self.passages["icb-financial-reporting-note"]
        self.assertEqual((platform["pdf_page_number"], note["pdf_page_number"]), (57, 59))
        self.assertEqual(platform["letter_id"], note["letter_id"])
        self.assertEqual(platform["linked_passage_ids"], [note["passage_id"]])
        self.assertIn("reflected in Corporate", note["clean_text"])
        self.assertEqual(note["role"], "footnote")
        self.assertEqual(note["entity_scope"], "ICB_reporting")
        self.assertTrue(platform["linked_chunk_ids"])

    def test_raw_span_provenance_and_unknown_dates(self):
        pages = {(p["document_id"], p["pdf_page_number"]): p for line in (self.output / "raw_pages.jsonl").read_text().splitlines() if (p := json.loads(line))}
        for p in self.passages.values():
            raw = pages[(p["document_id"], p["pdf_page_number"])]["raw_text"]
            self.assertEqual(raw[p["source_char_start"]:p["source_char_end"]], p["source_excerpt"])
            self.assertEqual(hashlib.sha256(raw.encode()).hexdigest(), p["raw_page_text_sha256"])
            self.assertIsNone(p["publication_date"])
            self.assertTrue(p["retrieved_at"])
        self.assertIn("Forward-looking", self.passages["icb-germany-plan"]["temporal_context"])

    def test_stable_ids_and_outputs(self):
        second = self.output.parent / "second"
        build(ROOT, self.annotations, second)
        for name in ("raw_pages.jsonl", "passages.jsonl", "chunks.jsonl", "summary.json"):
            self.assertEqual((self.output / name).read_bytes(), (second / name).read_bytes())
        self.assertEqual(len({c["chunk_id"] for c in self.chunks}), len(self.chunks))

    def test_wrong_source_hash_fails_without_output(self):
        annotations = json.loads(self.annotations.read_text())
        annotations["documents"][0]["sha256"] = "0" * 64
        bad = self.output.parent / "bad-annotations.json"
        bad.write_text(json.dumps(annotations))
        destination = self.output.parent / "bad-output"
        with self.assertRaises(ValueError):
            build(ROOT, bad, destination)
        self.assertFalse(destination.exists())

    def test_evaluation_answers_and_old_exports_are_not_ingested(self):
        fixture = self.output.parent / "isolated-source-root"
        (fixture / "data/raw").mkdir(parents=True)
        (fixture / "data/processed").mkdir()
        (fixture / "evaluation").mkdir()
        (fixture / "data/source_manifest.json").write_bytes((ROOT / "data/source_manifest.json").read_bytes())
        source = ROOT / "data/raw/jpmc_annual_report_2025.pdf"
        (fixture / "data/raw/jpmc_annual_report_2025.pdf").symlink_to(source)
        sentinel = "DO_NOT_INDEX_EVALUATION_SENTINEL"
        (fixture / "evaluation/dev_questions.json").write_text(sentinel)
        (fixture / "data/processed/pages.jsonl").write_text(sentinel)
        isolated = self.output.parent / "isolated-output"
        build(fixture, self.annotations, isolated)
        for output in isolated.iterdir():
            self.assertNotIn(sentinel, output.read_text())
        self.assertEqual((isolated / "chunks.jsonl").read_bytes(), (self.output / "chunks.jsonl").read_bytes())


if __name__ == "__main__":
    unittest.main()
