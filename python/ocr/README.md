# Read a scan or create a searchable PDF

[Set up Python and your API key](../../README.md#get-started). Run from
the repository root with `requests`. **OCR is metered by page.** To try
PDF creation without uploading a scan, [start with the included XML](#create-a-searchable-pdf).

## Read a scanned page

Try the [notice image](../../samples/images/notice.jpg). This single request
prints the text and keeps the word positions for the next step:

```sh
python python/ocr/ocr.py samples/images/notice.jpg --save-xml notice.xml
```

Look for “Library notice” and “Saturday” in the terminal, and `notice.xml`
in your current directory. Choose a new XML filename before running again.
For your own file, replace the image path with a JPEG or PDF path.

[ocr.py](ocr.py) uploads a multipart field named `file` to `/v1/ocr`.
By default it prints the recognized words in line order with blank lines
between pages. Omit `--save-xml notice.xml` for text only. Use `--xml`
instead for raw XML on standard output. **Each run uploads the file again.**

## Create a searchable PDF

**Choose one input.** If you just saved `notice.xml`:

```sh
python python/ocr/text_pdf.py notice.xml --output searchable.pdf
```

Or use the [included example XML](../../samples/documents/scan.xml) directly:

```sh
python python/ocr/text_pdf.py samples/documents/scan.xml --output searchable.pdf
```

Open `searchable.pdf` and search for “library” or copy a sentence.
[text_pdf.py](text_pdf.py) sends the original XML to `/v1/ocr/text-pdf`.
This is a live, authenticated request, but it does not repeat OCR. The
result is a new text PDF, not the original image with a hidden text layer.

If the script rejects your XML, check that it contains OCR data, not the
plain-text transcript. If the PDF already exists, choose another output path.
