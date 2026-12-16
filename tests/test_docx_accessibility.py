"""Pin the fourth-pass accessibility metadata in the docx report.

Stdlib only (zipfile + ElementTree), so these run on any python3:
    python3 -m unittest discover -s tests -v

The report's 40 images carried alt text (`wp:docPr/@descr`) holding
local Windows cache paths or nothing, and no paragraph carried a
heading outline level, so screen-reader users got file paths read
aloud and no heading navigation. Pins: no path-like alt text, every
image described, the three pre-existing descriptions kept, and the
31 heading paragraphs carrying the document's own TOC levels.
"""
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOCX_PATH = REPO / "Project Report - Bike Rental.docx"

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"

# (heading text, outline level) in document order, mirroring the
# report's own Contents hierarchy (Chapters > numbered sections).
EXPECTED_HEADINGS = [
    ("Contents", "0"),
    ("Chapter 1", "0"), ("Introduction", "1"),
    ("Problem Statement", "2"), ("Data", "2"),
    ("Chapter 2", "0"), ("Methodology", "1"), ("Pre-Processing", "2"),
    ("Missing Value Analysis", "3"), ("Outlier Analysis", "3"),
    ("Feature Selection", "3"), ("Feature Scaling", "3"),
    ("Modelling", "2"), ("Model Selection", "3"), ("Model Evaluation", "3"),
    ("Decision Tree", "3"), ("Implementation", "4"),
    ("Random Forest", "3"), ("Implementation", "4"),
    ("Linear regression", "3"), ("Implementation", "4"),
    ("Chapter 3", "0"), ("Conclusion", "1"),
    ("3.1 Model Selection", "2"), ("3.2 Output", "2"),
    ("3.3 Interesting Patterns", "2"),
    ("3.3.1 Relationship between dteday and cnt", "3"),
    ("3.3.2 Relationship between workingday and cnt", "3"),
    ("3.3.3 Relationship between weathersit and cnt", "3"),
    ("3.3.4 Relationship between (temp/hum/windspeed) and cnt", "3"),
    ("References", "0"),
]


def load_document():
    with zipfile.ZipFile(DOCX_PATH) as z:
        return ET.fromstring(z.read("word/document.xml"))


ROOT = load_document()
DESCRS = [d.get("descr") for d in ROOT.iter(f"{{{WP}}}docPr")]


def paragraph_text(p):
    return "".join(t.text or "" for t in p.iter(f"{{{W}}}t")).strip()


class DocxAltTextTests(unittest.TestCase):
    def test_every_image_has_alt_text_without_local_paths(self):
        self.assertEqual(len(DESCRS), 40)
        for descr in DESCRS:
            self.assertTrue(descr and descr.strip(), "empty alt text")
            self.assertNotIn("INetCache", descr)
            self.assertNotIn("\\", descr)

    def test_alt_text_comes_from_figure_captions_and_labels(self):
        # Multi-image figures are numbered within their caption span;
        # the three pre-existing descriptions stay byte-identical;
        # screenshots listed under a label take the label as alt text.
        self.assertTrue(DESCRS[0].startswith("Fig 2.1 Outlier Analysis"))
        self.assertTrue(DESCRS[0].endswith("(image 1 of 6)"))
        self.assertTrue(DESCRS[5].endswith("(image 6 of 6)"))
        self.assertEqual(DESCRS[20], "Image result for decision tree structure")
        self.assertEqual(DESCRS[23], "Image result for random forest regressor")
        self.assertTrue(DESCRS[25].startswith("Image result for multiple linear regression"))
        self.assertEqual(DESCRS[29], "Decision Tree output")
        self.assertEqual(DESCRS[30], "Random Forest output")
        self.assertEqual(DESCRS[31], "Linear Regression output")


class DocxHeadingTests(unittest.TestCase):
    def test_headings_carry_toc_outline_levels(self):
        found = []
        for p in ROOT.iter(f"{{{W}}}p"):
            pPr = p.find(f"{{{W}}}pPr")
            if pPr is None:
                continue
            ol = pPr.find(f"{{{W}}}outlineLvl")
            if ol is not None:
                found.append((paragraph_text(p), ol.get(f"{{{W}}}val")))
        self.assertEqual(found, EXPECTED_HEADINGS)


if __name__ == "__main__":
    unittest.main()
