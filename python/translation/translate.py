"""Translate text into another language using the Bhashini.ai REST API."""

import argparse
import os

import requests


def translate(text, source, target):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not (text.strip() and source.strip() and target.strip()):
        raise SystemExit("Text, source and target must not be blank.")

    response = requests.post(
        "https://tts.bhashini.ai/v1/translate",
        headers={"X-API-KEY": api_key},
        json={"inputText": text, "inputLanguage": source, "outputLanguage": target},
        timeout=60,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise SystemExit("Translation failed (HTTP {}).".format(response.status_code))

    # The response is UTF-8 text, not JSON.
    result = response.content.decode("utf-8").strip()
    if not result:
        raise SystemExit("The service returned no text.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="Text to translate")
    parser.add_argument("--source", required=True, help="Input language, e.g. Hindi")
    parser.add_argument("--target", required=True, help="Output language, e.g. Kannada")
    args = parser.parse_args()
    try:
        print(translate(args.text, args.source, args.target))
    except requests.RequestException:
        raise SystemExit("Could not reach the translation service. Check your connection.") from None
