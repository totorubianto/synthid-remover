import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image


SCRIPT = Path(__file__).with_name("create_variants.py")


class CreateVariantsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.original = self.directory / "original.png"
        self.processed = self.directory / "processed.png"
        self.output = self.directory / "variants.zip"
        Image.new("RGB", (20, 20), "red").save(self.original)
        Image.new("RGB", (20, 20), "blue").save(self.processed)

    def run_script(self, *options):
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                str(self.original),
                str(self.processed),
                str(self.output),
                *options,
            ],
            capture_output=True,
            text=True,
        )

    def test_combinations_restore_only_selected_regions(self):
        result = self.run_script(
            "--region", "fixed", "1", "1", "3", "3",
            "--region", "optional", "16", "16", "19", "19",
            "--always", "fixed",
            "--count", "2",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.output) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {"variasi-01.png", "variasi-02.png", "keterangan.txt"},
            )
            first = Image.open(BytesIO(archive.read("variasi-01.png"))).convert("RGB")
            second = Image.open(BytesIO(archive.read("variasi-02.png"))).convert("RGB")
            self.assertEqual(first.getpixel((1, 1)), (255, 0, 0))
            self.assertEqual(first.getpixel((17, 17)), (0, 0, 255))
            self.assertEqual(second.getpixel((17, 17)), (255, 0, 0))
            self.assertIn("variasi-02.png: fixed, optional", archive.read("keterangan.txt").decode())

    def test_invalid_regions_or_too_many_variants_do_not_create_output(self):
        invalid = self.run_script("--region", "bad", "0", "0", "21", "1", "--count", "1")
        self.assertNotEqual(invalid.returncode, 0)
        self.assertFalse(self.output.exists())
        too_many = self.run_script("--region", "only", "0", "0", "1", "1", "--count", "3")
        self.assertNotEqual(too_many.returncode, 0)
        self.assertFalse(self.output.exists())

    def test_default_produces_ten_images_and_a_guide(self):
        result = self.run_script(
            "--region", "fixed", "1", "1", "2", "2",
            "--region", "a", "3", "3", "4", "4",
            "--region", "b", "5", "5", "6", "6",
            "--region", "c", "7", "7", "8", "8",
            "--region", "d", "9", "9", "10", "10",
            "--always", "fixed",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.output) as archive:
            self.assertEqual(len(archive.namelist()), 11)
            self.assertIn("variasi-10.png", archive.namelist())
            self.assertIsNone(archive.testzip())

    def test_existing_output_is_not_overwritten(self):
        self.output.write_bytes(b"keep")
        result = self.run_script("--region", "a", "0", "0", "1", "1", "--count", "1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
