"""Regression checks for the optional, local page-54 extraction comparison."""

from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get("BANKING_REPORTS_ROOT", PROJECT))
sys.path.insert(0, str(PROJECT / "scripts"))
from compare_page_54 import compare, inspect_text


class TextChecks(unittest.TestCase):
    def test_growth_and_total_must_stay_paired(self):
        for split in (" -\n", "\u00ad\n", ""):
            sentence = f"digital engage{split}ment by 5% (to 75 million)"
            self.assertTrue(inspect_text(sentence)["digital_pair"])
            self.assertFalse(inspect_text(sentence.replace("75", "94"))["digital_pair"])


@unittest.skipUnless(find_spec("pymupdf") and (ROOT / "data/raw/jpmc_annual_report_2025.pdf").is_file(),
                     "Requires the local report and requirements-compare.txt")
class ComparePage54(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.results = compare(ROOT, cls.folder)

    def test_raw_text_and_layout_checks(self):
        for name, count in (("pypdf", 6), ("pymupdf", 1)):
            text = (self.folder / f"2025-p54-{name}.txt").read_text(encoding="utf-8")
            metrics = self.results[name]
            self.assertEqual(metrics, inspect_text(text))
            self.assertEqual(metrics["plus_four_cagr"], count)
            self.assertTrue(metrics["title_in_sentence"])
            self.assertTrue(metrics["customer_pair"])
            self.assertTrue(metrics["digital_pair"])
            self.assertFalse(metrics["unbroken_phrase"])

    def test_business_names_and_cagr_against_visual_review(self):
        saved = json.loads((self.folder / "2025-p54-metrics.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["page_specific_chart_check"], {
            "Consumer Banking": "+4% CAGR", "Business Banking": "+8% CAGR",
            "Wealth Management": "+12% CAGR", "Credit Card": "+7% CAGR",
            "Auto": "+5% CAGR", "Home Lending": "-11% CAGR",
        })
