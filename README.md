# PDFS to One

A small interactive Python script that merges every PDF in a selected directory into one PDF.

## Why I built this

This was one of my early Python projects. I had only recently started learning Python and was becoming interested in automating small repetitive or annoying tasks whenever I could.

At the time, I needed to combine several PDF files into one. Instead of searching for an online tool, I wanted to see whether I could solve the problem myself with the Python I had just learned. The first version was mainly a learning exercise, but it also solved a real problem for me.

## What it does

The script:

- asks for a directory containing PDF files;
- asks for an output filename;
- finds files ending in `.pdf` case-insensitively, including `.PDF`;
- sorts the input filenames in deterministic lexical order;
- merges every page into one output PDF;
- refuses to overwrite an existing output file;
- fails without creating an output when no PDFs are found or an input is invalid.

The project uses the modern [`pypdf`](https://pypi.org/project/pypdf/) library. Local PDF files are intentionally ignored by Git, so the repository does not include sample PDFs.

## Requirements

- Python 3.9 or newer
- Dependencies listed in `requirements.txt`

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Usage

```bash
python pdfs_to_one.py
```

Example interaction:

```text
Folder path to PDFs that need merging? /home/user/documents/pdfs
What should I call the merged file? combined
Merged 3 PDF files (12 pages) into: /home/user/documents/pdfs/combined.pdf
```

The output is created inside the selected directory. If the supplied name does not end in `.pdf`, the extension is added automatically.

## Input ordering

Inputs are sorted lexically by filename using case-insensitive comparison, with the exact filename as a deterministic tie-breaker. Prefix filenames when you need a specific order:

```text
01-introduction.pdf
02-notes.PDF
03-appendix.pdf
```

## Output protection

If the chosen output already exists, the script exits with an error instead of overwriting it. Publication is also protected against another process creating that destination while the merge is running.

## Current limitations

- Every PDF in the selected directory is merged; individual file selection is not available.
- Ordering is lexical, not natural numeric ordering.
- A malformed, encrypted, or password-protected input can stop the merge.
- The destination filesystem must support hard links for safe final publication.
- Large PDFs may require substantial memory.

## Tests

The offline test suite generates temporary PDFs and does not require committed fixtures or network access.

```bash
python -m unittest discover -s tests -v
```

It covers ordering, mixed-case extensions, page count and order, input integrity, empty directories, existing and concurrently created outputs, malformed input, and partial-output cleanup.

## License

This project is licensed under the [MIT License](LICENSE).
