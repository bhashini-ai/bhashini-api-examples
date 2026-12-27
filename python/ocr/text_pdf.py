"""Create a searchable PDF from saved Bhashini.ai OCR XML without repeating OCR."""

import argparse
import os
from pathlib import Path
from xml.etree import ElementTree

import requests


def create_text_pdf(path, output):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if output.suffix.lower() != ".pdf":
        raise SystemExit("The output filename must end in .pdf.")
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise SystemExit("Choose a new output filename in an existing directory.")

    xml = path.read_bytes()
    try:
        root = ElementTree.fromstring(xml)
    except (ElementTree.ParseError, LookupError, ValueError):
        raise SystemExit("Expected OCR XML. Save the result of ocr.py with --xml.") from None
    if root.tag.split("}")[-1] != "document" or root.find("{*}page") is None:
        raise SystemExit("Expected a Bhashini.ai OCR document with at least one page.")

    # Send the original XML, including word positions, rather than extracted text.
    response = requests.post(
        "https://tts.bhashini.ai/v1/ocr/text-pdf",
        headers={"X-API-KEY": api_key, "Content-Type": "application/xml; charset=utf-8"},
        data=xml,
        timeout=120,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise SystemExit(f"PDF generation failed (HTTP {response.status_code}).")
    mime_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if mime_type != "application/pdf" or not response.content.startswith(b"%PDF-"):
        raise SystemExit("Expected a PDF response. No file was written.")
    with output.open("xb") as pdf:
        pdf.write(response.content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="XML returned by ocr.py --xml")
    parser.add_argument("--output", required=True, type=Path, help="New PDF filename")
    args = parser.parse_args()
    try:
        create_text_pdf(args.file, args.output)
    except requests.RequestException:
        raise SystemExit("Could not complete the PDF generation request.") from None
    except OSError:
        raise SystemExit("Cannot read the XML or save the PDF. Check paths and permissions.") from None
    print(f"Searchable PDF saved to {args.output}")
