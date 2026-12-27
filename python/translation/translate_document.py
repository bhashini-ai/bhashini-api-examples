"""Translate an HTML, DOC, DOCX or text-based PDF file with Bhashini.ai."""

import argparse
import os
from pathlib import Path

import requests


FORMATS = {
    ".html": "text/html",
    ".htm": "text/html",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pdf": "application/pdf",
}


def translate_document(path, source, target, output):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not source.strip() or not target.strip() or target == "Auto":
        raise SystemExit("Specify both languages. Only the source can be Auto.")
    suffix = path.suffix.lower()
    if suffix not in FORMATS:
        raise SystemExit("Choose an HTML, DOC, DOCX or text-based PDF file.")
    mime_type = FORMATS[suffix]
    if FORMATS.get(output.suffix.lower()) != mime_type:
        raise SystemExit("Use the same document format for input and output.")
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise SystemExit("Choose a new output filename in an existing directory.")
    if not path.is_file() or not path.stat().st_size:
        raise SystemExit("Choose an existing, nonempty input document.")

    with path.open("rb") as document:
        response = requests.post(
            "https://tts.bhashini.ai/v1/translate/document",
            headers={"X-API-KEY": api_key},
            data={"inputLanguage": source, "outputLanguage": target},
            files={"file": ("document" + suffix, document, mime_type)},
            timeout=300,
            allow_redirects=False,
        )
    if response.status_code != 200:
        raise SystemExit(f"Document translation failed (HTTP {response.status_code}).")
    returned_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if not response.content or returned_type not in (mime_type, "application/octet-stream"):
        raise SystemExit("Expected a translated document, but received an empty or unexpected response.")

    # Use the requested local path, never a filename supplied by the server.
    with output.open("xb") as translated:
        translated.write(response.content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Document to translate")
    parser.add_argument("--source", required=True, help="Input language, e.g. English or Auto")
    parser.add_argument("--target", required=True, help="Output language, e.g. Hindi")
    parser.add_argument("--output", required=True, type=Path, help="New file in the same format")
    args = parser.parse_args()
    try:
        translate_document(args.file, args.source, args.target, args.output)
    except requests.RequestException:
        raise SystemExit("Could not complete the document translation request.") from None
    except OSError:
        raise SystemExit("Cannot read the document or save the translation. Check paths and permissions.") from None
    print(f"Translation saved to {args.output}")
