"""Offline regression tests for the interactive PDF merger."""

from __future__ import annotations

import builtins
import contextlib
import hashlib
import importlib.util
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pypdf import PdfReader, PdfWriter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "pdfs_to_one.py"


def create_pdf(path: Path, page_widths: list[float]) -> None:
    """Create a small PDF whose page widths identify its page order."""
    writer = PdfWriter()
    for width in page_widths:
        writer.add_blank_page(width=width, height=500)
    with path.open("wb") as output_file:
        writer.write(output_file)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_script(directory: Path, output_name: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=f"{directory}\n{output_name}\n",
        text=True,
        capture_output=True,
        check=False,
    )


def temporary_outputs(directory: Path, output_name: str) -> list[Path]:
    return list(directory.glob(f".{output_name}.*.tmp"))


class PdfsToOneTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_merges_in_lexical_order_with_case_insensitive_extensions(self) -> None:
        # Creation order deliberately differs from lexical filename order.
        create_pdf(self.directory / "03-gamma.pdf", [301, 302, 303])
        create_pdf(self.directory / "01-alpha.pdf", [101])
        create_pdf(self.directory / "02-beta.PDF", [201, 202])
        (self.directory / "notes.txt").write_text("not a PDF", encoding="utf-8")

        inputs = [
            self.directory / "01-alpha.pdf",
            self.directory / "02-beta.PDF",
            self.directory / "03-gamma.pdf",
        ]
        hashes_before = {path: sha256(path) for path in inputs}

        result = run_script(self.directory, "merged")
        output = self.directory / "merged.pdf"

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(output.exists())
        reader = PdfReader(output)
        widths = [float(page.mediabox.width) for page in reader.pages]
        self.assertEqual(widths, [101, 201, 202, 301, 302, 303])
        self.assertEqual(len(reader.pages), 6)
        self.assertIn("Merged 3 PDF files (6 pages)", result.stdout)
        self.assertEqual(
            {path: sha256(path) for path in inputs},
            hashes_before,
            "An input PDF was modified",
        )
        self.assertEqual(temporary_outputs(self.directory, output.name), [])

    def test_empty_directory_fails_without_output(self) -> None:
        result = run_script(self.directory, "empty-result")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no PDF files found", result.stderr)
        self.assertFalse((self.directory / "empty-result.pdf").exists())
        self.assertEqual(temporary_outputs(self.directory, "empty-result.pdf"), [])

    def test_existing_output_is_not_overwritten(self) -> None:
        source = self.directory / "01-source.pdf"
        output = self.directory / "merged.pdf"
        create_pdf(source, [101])
        create_pdf(output, [999])
        hashes_before = {source: sha256(source), output: sha256(output)}

        result = run_script(self.directory, "merged")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("output file already exists", result.stderr)
        self.assertEqual({path: sha256(path) for path in hashes_before}, hashes_before)
        self.assertEqual(temporary_outputs(self.directory, output.name), [])

    def test_malformed_input_fails_without_partial_output(self) -> None:
        source = self.directory / "01-good.pdf"
        malformed = self.directory / "02-broken.pdf"
        output = self.directory / "merged.pdf"
        create_pdf(source, [101])
        malformed.write_bytes(b"This is not a PDF.\n")
        hashes_before = {source: sha256(source), malformed: sha256(malformed)}

        result = run_script(self.directory, "merged")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(malformed.name, result.stderr)
        self.assertFalse(output.exists())
        self.assertEqual({path: sha256(path) for path in hashes_before}, hashes_before)
        self.assertEqual(temporary_outputs(self.directory, output.name), [])

    def test_concurrently_created_destination_is_not_overwritten(self) -> None:
        source = self.directory / "input.pdf"
        destination = self.directory / "merged.pdf"
        marker = b"concurrently created destination\n"
        create_pdf(source, [101])
        source_hash = sha256(source)

        spec = importlib.util.spec_from_file_location("pdfs_to_one_under_test", SCRIPT)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        real_link = module.os.link

        def create_destination_then_link(source_path, destination_path):
            Path(destination_path).write_bytes(marker)
            return real_link(source_path, destination_path)

        stdout = io.StringIO()
        stderr = io.StringIO()
        with (
            mock.patch.object(
                builtins,
                "input",
                side_effect=[str(self.directory), "merged"],
            ),
            mock.patch.object(module.os, "link", side_effect=create_destination_then_link),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            status = module.main()

        self.assertNotEqual(status, 0)
        self.assertEqual(destination.read_bytes(), marker)
        self.assertEqual(sha256(source), source_hash)
        self.assertIn("output file already exists", stderr.getvalue())
        self.assertEqual(temporary_outputs(self.directory, destination.name), [])


if __name__ == "__main__":
    unittest.main()
