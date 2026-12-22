import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import ezdxf
from check_dxfs import check


class ProductionDXFTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "Openings" / "W-O-M-2" / "W-O-M-2_cnc"
        self.folder.mkdir(parents=True)
        self.csv = self.folder / "W-O-M-2_production.csv"
        self.csv.write_text("Label,Quantity\nW-O-M-2-A,2\n", encoding="utf-8-sig")
        self.part = self.folder / "W-O-M-2-A.dxf"

    def test_one_drawing_per_label_regardless_of_quantity(self):
        doc = ezdxf.new()
        doc.modelspace().add_line((0, 0), (1, 0))
        doc.saveas(self.part)
        (self.root / "TIES.dxf").write_bytes(b"")
        self.assertEqual(check(self.root), [])

    def test_missing_and_unlisted_files(self):
        (self.folder / "other.dxf").write_bytes(b"")
        errors = "\n".join(check(self.root))
        self.assertIn("W-O-M-2_production.csv:2", errors)
        self.assertIn("missing W-O-M-2-A.dxf", errors)
        self.assertIn("other.dxf", errors)
        self.assertIn("not listed", errors)

    def test_empty_corrupt_and_blank_drawings(self):
        self.part.write_bytes(b"")
        self.assertIn("empty file", check(self.root)[0])
        self.part.write_bytes(b"broken DXF")
        self.assertIn("unreadable", check(self.root)[0])
        ezdxf.new().saveas(self.part)
        self.assertIn("empty model space", check(self.root)[0])

    def test_reports_all_empty_parts_in_a_block(self):
        labels = ["W-O-M-2-A", "W-O-M-2-B"]
        rows = "".join(f"{label},1\n" for label in labels)
        self.csv.write_text("Label,Quantity\n" + rows, encoding="utf-8")
        for label in labels:
            (self.folder / f"{label}.dxf").touch()
        errors = check(self.root)
        self.assertEqual(len(errors), 2)
        for label, error in zip(labels, errors):
            self.assertIn(f"{label}.dxf: empty file", error)

    def test_missing_or_unusable_table(self):
        for contents in (
            "",
            "Name,Quantity\nA,1\n",
            "Label,Quantity\n",
            "Label,Quantity\n,1\n",
        ):
            with self.subTest(contents=contents):
                self.csv.write_text(contents, encoding="utf-8")
                self.assertIn(self.csv.name, check(self.root)[0])
        self.csv.unlink()
        self.assertIn("production.csv", check(self.root)[0])

    def test_no_production_folders(self):
        self.assertTrue(check(self.root / "missing"))
