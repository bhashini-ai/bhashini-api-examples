import argparse
import os
import json
import re
import requests

# === CONFIGURATION ===
BASE_URL = "https://tts.bhashini.ai"
OUTPUT_FILE = "tts_output.mp3"

def synthesize_tts(text: str, language: str, voice_name: str, model=None, style=None):
    """Send TTS synthesis request to /v1/synthesize endpoint."""
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    headers = {"Content-Type": "application/json", "X-API-KEY": api_key}
    url = f"{BASE_URL}/v1/synthesize"

    payload = {
        "text": text,
        "language": language,
        "voiceName": voice_name
    }
    if model is not None:
        payload["ttsModelType"] = f"TTS {model}"
    if style is not None:
        payload["voiceStyle"] = style

    resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=120, allow_redirects=False)
    resp.raise_for_status()

    # The response body is raw audio bytes (not JSON)
    if resp.headers.get("Content-Type", "").startswith("audio"):
        audio_bytes = resp.content
        with open(OUTPUT_FILE, "wb") as f:
            f.write(audio_bytes)
        print(f"Audio written to {OUTPUT_FILE}")
    else:
        print("Non-audio response:", resp.text)

if __name__ == "__main__":
    text = "सौर मंडल में सूर्य और वह खगोलीय पिंड सम्मलित हैं, जो इस मंडल में एक दूसरे से गुरुत्वाकर्षण बल द्वारा बंधे हैं।"
    parser = argparse.ArgumentParser(description="Save synthesized speech to tts_output.mp3.")
    parser.add_argument("--text", default=text, help="Sentence to speak (default: Hindi sample)")
    parser.add_argument("--language", default="Hindi")
    parser.add_argument("--voice", default="Male1")
    parser.add_argument("--model", type=str.lower, choices=("v2", "v3"),
                        help="Speech model for a catalog voice (default: let the API choose)")
    parser.add_argument("--style", type=str.strip, help="Style supported by the voice (default: Neutral)")
    args = parser.parse_args()
    if not all(value.strip() for value in (args.text, args.language, args.voice)) or args.style == "":
        parser.error("Text, language, voice and style must not be blank.")
    if args.model and re.fullmatch(r"(?:Male|Female)\d+", args.voice.strip(), re.IGNORECASE):
        parser.error("TTS v2 and v3 require a catalog voice. Use --voice kn-f1 for Kannada or en-kn-f1 for English.")
    synthesize_tts(args.text, args.language, args.voice, model=args.model, style=args.style)
