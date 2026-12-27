"""Translate a sentence and save the spoken translation as an MP3 in one request."""

import argparse
import os
import re
from pathlib import Path

import requests


def translate_and_synthesize(text, source, target, voice, output, model=None, style=None):
    key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not text.strip() or not voice.strip():
        raise SystemExit("Provide nonblank text and a voice name.")
    if not source or not target or source == target or "Auto" in (source, target):
        raise SystemExit("Choose two different, explicit languages, e.g. Kannada and English.")
    if output.suffix.lower() != ".mp3" or not output.parent.is_dir() or output.exists() or output.is_symlink():
        raise SystemExit("Choose a new .mp3 filename in an existing directory.")

    # The server translates the input before synthesizing it. No separate /translate call.
    payload = {"text": text, "language": source, "translateToLanguage": target, "voiceName": voice}
    if model is not None:
        payload["ttsModelType"] = f"TTS {model}"
    if style is not None:
        payload["voiceStyle"] = style
    response = requests.post(
        "https://tts.bhashini.ai/v1/synthesize",
        headers={"X-API-KEY": key},
        json=payload,
        timeout=120,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise SystemExit(f"Speech synthesis failed (HTTP {response.status_code}).")
    mime = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if mime != "audio/mpeg" or not response.content:
        raise SystemExit("Expected MP3 audio. No file was written.")
    with output.open("xb") as audio:
        audio.write(response.content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="Sentence to translate")
    parser.add_argument("--source", required=True, type=str.strip, help="Input language, e.g. Kannada")
    parser.add_argument("--target", required=True, type=str.strip, help="Spoken language, e.g. English")
    parser.add_argument("--voice", default="Female1", help="Voice for the spoken translation (default: Female1)")
    parser.add_argument("--model", type=str.lower, choices=("v2", "v3"),
                        help="Speech model for a catalog voice (default: let the API choose)")
    parser.add_argument("--style", type=str.strip, help="Style supported by the voice (default: Neutral)")
    parser.add_argument("--output", required=True, type=Path, help="New MP3 filename")
    args, unknown = parser.parse_known_args()
    if unknown:
        parser.error("Unexpected arguments. Use --help and set BHASHINI_API_KEY in your environment.")
    if args.style == "":
        parser.error("Voice style must not be blank.")
    if args.model and re.fullmatch(r"(?:Male|Female)\d+", args.voice.strip(), re.IGNORECASE):
        parser.error("TTS v2 and v3 require a catalog voice. Use --voice kn-f1 for Kannada or en-kn-f1 for English.")
    try:
        translate_and_synthesize(args.text, args.source, args.target, args.voice, args.output,
                                 model=args.model, style=args.style)
    except requests.RequestException:
        raise SystemExit("Could not complete the speech synthesis request.") from None
    except OSError:
        raise SystemExit("Cannot save the audio. Check the output path and permissions.") from None
    print(f"Audio saved to {args.output}")
