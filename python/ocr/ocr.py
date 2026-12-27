"""Extract printed text from a PDF or JPEG using the Bhashini.ai REST API."""

import argparse
import os
from pathlib import Path
import sys
from uuid import uuid4
from xml.etree import ElementTree

import requests


def recognize(path):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")

    suffix = path.suffix.lower()
    if suffix not in (".pdf", ".jpg", ".jpeg"):
        raise SystemExit("Choose a PDF or JPEG file.")
    mime_type = "application/pdf" if suffix == ".pdf" else "image/jpeg"
    # Give each upload its own name without sending the local filename.
    upload_name = uuid4().hex + suffix
    with path.open("rb") as document:
        response = requests.post(
            "https://tts.bhashini.ai/v1/ocr",
            headers={"X-API-KEY": api_key},
            files={"file": (upload_name, document, mime_type)},
            timeout=120,
            allow_redirects=False,
        )
    if response.status_code != 200:
        raise SystemExit("OCR failed (HTTP {}).".format(response.status_code))
    return response.content


def extract_text(xml):
    # The OCR XML stores recognized words in the unicode attribute.
    root = ElementTree.fromstring(xml)
    pages = []
    for page in root.findall("{*}page"):
        lines = []
        for line in page.findall("{*}block/{*}line"):
            words = [word.get("unicode", "").strip() for word in line.findall("{*}word")]
            text = " ".join(filter(None, words))
            if text:
                lines.append(text)
        if lines:
            pages.append("\n".join(lines))
    return "\n\n".join(pages)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Path to a PDF or JPEG file")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--xml", action="store_true", help="Return the original XML instead of plain text")
    output.add_argument("--save-xml", type=Path, help="Print text and also save the original XML to a new file")
    args = parser.parse_args()
    path = args.save_xml
    if path and (path.suffix.lower() != ".xml" or not path.parent.is_dir() or path.exists() or path.is_symlink()):
        parser.error("Choose a new .xml filename in an existing directory.")
    try:
        result = recognize(args.file)
        if args.xml:
            sys.stdout.buffer.write(result)
        else:
            text = extract_text(result)
            if not text:
                raise SystemExit("No text was recognized.")
            print(text)
            if path:
                try:
                    with path.open("xb") as saved:
                        saved.write(result)
                except OSError:
                    raise SystemExit("OCR completed but the XML could not be saved. Check output permissions.") from None
    except requests.RequestException:
        raise SystemExit("Could not reach the OCR service. Check your connection.") from None
    except OSError:
        raise SystemExit("Cannot read the document. Check the file path and permissions.") from None
    except ElementTree.ParseError:
        raise SystemExit("The service returned invalid OCR XML.") from None
