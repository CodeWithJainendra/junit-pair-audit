"""Synthetic, self-contained checks for the report validator."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

from audit import audit, InvalidReport


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("clean", "reference", "clean2", "reference2"):
            d = self.root / name
            d.mkdir()
            for suite in ("base", "new"):
                fail = name.startswith("clean") and suite == "new"
                root = ET.Element("testsuite", tests="2", failures="2" if fail else "0")
                for i in range(2):
                    case = ET.SubElement(root, "testcase", name=suite + str(i))
                    if fail:
                        ET.SubElement(case, "failure").text = "expected mismatch"
                ET.ElementTree(root).write(d / (suite + ".xml"))
                (d / (suite + ".rc")).write_text("1" if fail else "0")
        self.file = self.root / "reference2" / "new.xml"

    def check_pair(self):
        return audit(self.root, 2, 2, 2, ["expected mismatch"])

    def test_valid_pair_and_reordered_ids(self):
        tree = ET.parse(self.file)
        tree.getroot()[:] = list(reversed(tree.getroot()))
        tree.write(self.file)
        self.assertEqual(self.check_pair(), 16)

    def test_invalid_reports(self):
        orig = self.file.read_text()
        for name, edit in [
            ("duplicate", lambda x: x[0].set("name", "new1")),
            ("replaced", lambda x: x[0].set("name", "renamed")),
            ("dropped", lambda x: x.remove(x[0])),
            ("skip", lambda x: ET.SubElement(x[0], "skipped")),
            ("error", lambda x: ET.SubElement(x[1], "error")),
            ("count", lambda x: x.set("tests", "3")),
            ("negative", lambda x: x[0].set("time", "-1")),
            ("nan", lambda x: x[1].set("time", "NaN")),
            ("regression", lambda x: ET.SubElement(x[0], "failure")),
        ]:
            with self.subTest(name=name):
                root = ET.fromstring(orig)
                edit(root)
                ET.ElementTree(root).write(self.file)
                with self.assertRaises(InvalidReport):
                    self.check_pair()

    def test_unexpected_pass_or_infrastructure_failure(self):
        path = self.root / "clean" / "new.xml"
        for reason in (None, "network timeout"):
            with self.subTest(reason=reason):
                root = ET.parse(path).getroot()
                root[0].clear()
                root[0].set("name", "new0")
                if reason:
                    ET.SubElement(root[0], "failure").text = reason
                ET.ElementTree(root).write(path)
                with self.assertRaises(InvalidReport):
                    self.check_pair()

    def test_wrong_exit_status(self):
        self.file.with_suffix(".rc").write_text("1")
        with self.assertRaises(InvalidReport):
            self.check_pair()

    def test_missing_round(self):
        self.file.unlink()
        with self.assertRaises(FileNotFoundError):
            self.check_pair()

    def test_zero_rounds(self):
        with self.assertRaises(InvalidReport):
            audit(self.root, 0, 2, 2)
