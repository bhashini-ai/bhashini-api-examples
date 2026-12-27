"""Translate several texts in one Bhashini.ai REST request."""

import argparse
import os

import requests


def translate_batch(texts, source, target):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not texts or any(not text.strip() for text in texts):
        raise SystemExit("Supply at least one text. Each text must be nonblank.")
    if not source.strip() or not target.strip() or target == "Auto":
        raise SystemExit("Specify both languages. Only the source can be Auto.")

    # The endpoint expects a JSON array, with a language pair on each item.
    items = [
        {"inputText": text, "inputLanguage": source, "outputLanguage": target}
        for text in texts
    ]
    response = requests.post(
        "https://tts.bhashini.ai/v1/translate/batch",
        headers={"X-API-KEY": api_key},
        json=items,
        timeout=120,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise SystemExit(f"Batch translation failed (HTTP {response.status_code}).")
    try:
        result = response.json()
    except ValueError:
        raise SystemExit("Batch translation returned invalid JSON.") from None
    translations = result.get("translatedSentences") if isinstance(result, dict) else None
    if (not isinstance(translations, list) or len(translations) != len(items)
            or not all(isinstance(text, str) for text in translations)):
        raise SystemExit("Expected one translation per input, in the same order.")
    return translations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", action="append", required=True, help="Repeat once per text")
    parser.add_argument("--source", required=True, help="Input language, e.g. English or Auto")
    parser.add_argument("--target", required=True, help="Output language, e.g. Hindi")
    args = parser.parse_args()
    try:
        translations = translate_batch(args.text, args.source, args.target)
    except requests.RequestException:
        raise SystemExit("Could not complete the batch translation request.") from None

    # A failed item can be an empty string even when the request succeeded.
    missing = []
    for number, translation in enumerate(translations, start=1):
        if not translation.strip():
            missing.append(str(number))
        else:
            print(f"{number}. {translation}")
    if missing:
        raise SystemExit("No translation for item(s): " + ", ".join(missing))
