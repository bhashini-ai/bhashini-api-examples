"""Write the same words in another script using the Bhashini.ai REST API."""

import argparse
import os

import requests


def transliterate(text, source, target):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not (text.strip() and source.strip() and target.strip()):
        raise SystemExit("Text, source and target must not be blank.")

    response = requests.post(
        "https://tts.bhashini.ai/v1/transliterate",
        headers={"X-API-KEY": api_key},
        json={"inputText": text, "inputScript": source, "outputScript": target},
        timeout=60,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise SystemExit("Transliteration failed (HTTP {}).".format(response.status_code))

    # The response is UTF-8 text, not JSON.
    result = response.content.decode("utf-8").strip()
    if not result:
        raise SystemExit("The service returned no text.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="Text to transliterate")
    parser.add_argument("--source", required=True, help="Input script, e.g. Devanagari")
    parser.add_argument("--target", required=True, help="Output script, e.g. Kannada")
    args = parser.parse_args()
    try:
        print(transliterate(args.text, args.source, args.target))
    except requests.RequestException:
        raise SystemExit("Could not reach the transliteration service. Check your connection.") from None
