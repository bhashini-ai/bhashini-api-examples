"""Save streaming speech as MP3, WAV or raw PCM chunks. Press Ctrl+C to cancel."""

import argparse
import asyncio
import json
import math
import os
import re
from pathlib import Path

import websockets
from websockets.exceptions import WebSocketException


EXTENSIONS = {"MP3": "mp3", "WAV": "wav", "LINEAR16": "pcm"}


async def stop_synthesis(ws):
    # Stop is a control message, not a request for another audio chunk.
    try:
        await asyncio.wait_for(ws.send(json.dumps({"event": "Stop"})), timeout=2)
    except (asyncio.TimeoutError, OSError, WebSocketException):
        pass  # The connection may already be closing.


async def tts_client(text, language, voice_name, voice_style, api_key, encoding="MP3", speech_rate=1.0,
                     model=None):
    uri = f"wss://tts.bhashini.ai/stream/tts?encoding={encoding}"
    payload = {
        "event": "Synthesize",
        "ttsInput": {
            "text": text,
            "language": language,
            "voiceName": voice_name,
            "voiceStyle": voice_style,
            "speechRate": speech_rate,
        },
    }
    if model is not None:
        payload["ttsInput"]["ttsModelType"] = f"TTS {model}"
    async with websockets.connect(uri, subprotocols=[f"apikey.{api_key}"]) as ws:
        print("Receiving speech. Press Ctrl+C to cancel.")
        count = 0
        try:
            await ws.send(json.dumps(payload))
            while True:
                message = await asyncio.wait_for(ws.recv(), timeout=120)
                if isinstance(message, bytes):
                    if not message:
                        continue
                    path = Path(f"chunk_{count}.{EXTENSIONS[encoding]}")
                    path.write_bytes(message)
                    print(f"Saved {path} ({len(message)} bytes)")
                    count += 1
                    continue

                event = json.loads(message)
                if not isinstance(event, dict):
                    raise ValueError("Expected a WebSocket event")
                if event.get("event") == "error" or "error" in event:
                    # An error may arrive without a subsequent done or socket close.
                    code = event.get("error")
                    if code == "invalid_request":
                        raise SystemExit("Invalid synthesis request. Check the text, language, voice and style.")
                    if code in ("billing_rejected", "billing_temporarily_unavailable"):
                        raise SystemExit("Synthesis could not proceed. Check billing and available credits.")
                    if code in ("api_key_unauthorized", "authentication_temporarily_unavailable"):
                        raise SystemExit("Authentication failed. Check BHASHINI_API_KEY and service availability.")
                    raise SystemExit("The service reported a synthesis error.")
                if event.get("event") == "done":
                    if not count:
                        raise SystemExit("Synthesis ended without audio.")
                    print(f"Synthesis complete: {count} chunks.")
                    return
        except (asyncio.CancelledError, KeyboardInterrupt, asyncio.TimeoutError, OSError, ValueError):
            await stop_synthesis(ws)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--lang", required=True, help="Language, e.g. Hindi or Kannada")
    parser.add_argument("--voice", required=True, help="Voice name, e.g. hi-f1 or kn-f1")
    parser.add_argument("--model", type=str.lower, choices=("v2", "v3"),
                        help="Speech model for a catalog voice (default: let the API choose)")
    parser.add_argument("--style", default="Neutral", help="Voice style (default: Neutral)")
    parser.add_argument("--encoding", type=str.upper, choices=EXTENSIONS, default="MP3")
    parser.add_argument("--speech-rate", type=float, default=1.0, help="1.0 is normal; 1.25 is faster")

    args, unexpected = parser.parse_known_args()
    if unexpected:
        parser.error("Unexpected arguments. Use --help and set BHASHINI_API_KEY in your environment.")
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        parser.error("Set BHASHINI_API_KEY in your environment before running this example.")
    if not all(field.strip() for field in (args.text, args.lang, args.voice, args.style)):
        parser.error("Text, language, voice and style must not be blank.")
    if args.model and re.fullmatch(r"(?:Male|Female)\d+", args.voice.strip(), re.IGNORECASE):
        parser.error("TTS v2 and v3 require a catalog voice. Use --voice kn-f1 for Kannada or en-kn-f1 for English.")
    if not math.isfinite(args.speech_rate) or args.speech_rate <= 0:
        parser.error("Use a positive, finite speech rate.")
    try:
        asyncio.run(tts_client(args.text, args.lang, args.voice, args.style, api_key,
                               args.encoding, args.speech_rate, model=args.model))
    except (KeyboardInterrupt, asyncio.CancelledError):
        raise SystemExit("Synthesis cancelled. Already saved chunks are partial.") from None
    except asyncio.TimeoutError:
        raise SystemExit("Timed out waiting for speech. Check any saved chunks before retrying.") from None
    except (WebSocketException, OSError):
        raise SystemExit("Stream interrupted. Check the connection, API key and output directory.") from None
    except ValueError:
        raise SystemExit("Invalid event from the speech service.") from None

