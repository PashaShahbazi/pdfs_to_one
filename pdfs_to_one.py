#!/usr/bin/env python3
"""Merge all PDF files in a chosen directory into one PDF."""

import os
import sys
import tempfile
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter
except ImportError:
    print(
        "Error: the 'pypdf' package is required. Install it with: pip install pypdf",
        file=sys.stderr,
    )
    raise SystemExit(1)


def main() -> int:
    try:
        directory = Path(
            input("Folder path to PDFs that need merging? ").strip()
        ).expanduser()
        output_name = input("What should I call the merged file? ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nError: input was cancelled.", file=sys.stderr)
        return 1

    if not directory.is_dir():
        print(f"Error: directory does not exist: {directory}", file=sys.stderr)
        return 1

    if not output_name:
        print("Error: output filename cannot be empty.", file=sys.stderr)
        return 1

    if Path(output_name).name != output_name:
        print("Error: enter an output filename, not a path.", file=sys.stderr)
        return 1

    if not output_name.lower().endswith(".pdf"):
        output_name += ".pdf"

    output_path = directory / output_name
    if output_path.exists():
        print(f"Error: output file already exists: {output_path}", file=sys.stderr)
        return 1

    try:
        output_resolved = output_path.resolve()
        pdf_files = sorted(
            (
                path
                for path in directory.iterdir()
                if path.is_file()
                and path.suffix.lower() == ".pdf"
                and path.resolve() != output_resolved
            ),
            key=lambda path: (path.name.casefold(), path.name),
        )
    except OSError as error:
        print(f"Error: could not inspect '{directory}': {error}", file=sys.stderr)
        return 1

    if not pdf_files:
        print(f"Error: no PDF files found in: {directory}", file=sys.stderr)
        return 1

    writer = PdfWriter()
    total_pages = 0

    try:
        for pdf_path in pdf_files:
            with pdf_path.open("rb") as pdf_file:
                reader = PdfReader(pdf_file)
                for page in reader.pages:
                    writer.add_page(page)
                    total_pages += 1
    except Exception as error:  # noqa: BLE001
        print(f"Error: could not read '{pdf_path.name}': {error}", file=sys.stderr)
        return 1

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            dir=directory,
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            writer.write(temporary_file)

        try:
            os.link(temporary_path, output_path)
        except FileExistsError:
            print(f"Error: output file already exists: {output_path}", file=sys.stderr)
            return 1
    except Exception as error:  # noqa: BLE001
        print(f"Error: could not create '{output_path}': {error}", file=sys.stderr)
        return 1
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError as cleanup_error:
                print(
                    f"Warning: could not remove temporary file "
                    f"'{temporary_path}': {cleanup_error}",
                    file=sys.stderr,
                )

    print(
        f"Merged {len(pdf_files)} PDF files ({total_pages} pages) into: {output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
