"""Stream a short mono PCM16 WAV as one utterance, optionally translating it."""

import argparse
import asyncio
import json
import os
from pathlib import Path
import wave

import websockets
from websockets.exceptions import WebSocketException


URL = "wss://tts.bhashini.ai/stt/stream"
SAMPLE = Path(__file__).resolve().parents[2] / "samples/audio/telugu.wav"
RATE = 16000


def read_pcm(path):
    with wave.open(str(path), "rb") as recording:
        frames = recording.getnframes()
        if recording.getparams()[:3] != (1, 2, RATE) or not 0 < frames <= RATE * 30:
            raise SystemExit("Choose a 16 kHz mono PCM16 WAV of up to 30 seconds.")
        pcm = recording.readframes(frames)
        if len(pcm) != frames * 2:
            raise SystemExit("Incomplete WAV recording.")
        return pcm


async def send_recording(ws, pcm):
    # No VAD: each packet asks for an interim result. Send one second at a time.
    for offset in range(0, len(pcm), RATE * 2):
        packet = pcm[offset:offset + RATE * 2]
        await ws.send(packet)
        await asyncio.sleep(len(packet) / (RATE * 2))
    await ws.send('{"event":"stop"}')


async def receive(ws):
    async for message in ws:
        result = json.loads(message)
        if not isinstance(result, dict) or "error" in result or result.get("event") == "language_detection_failed":
            raise RuntimeError("Speech request failed.")
        if "transcript" in result:
            final = result.get("isFinal") is True
            print("Final:" if final else "Interim:", result["transcript"], flush=True)
            if "translatedTranscript" in result:
                print("Translation:", result["translatedTranscript"], flush=True)
            if final:
                return
    raise RuntimeError("Closed before final transcript.")


async def stream(pcm, language, target, key):
    start = {
        "event": "start", "language": language, "useVad": False,
        "inputEncoding": {"encoding": "linear16", "samplingRate": RATE, "bitsPerSample": 16,
                          "numChannels": 1, "isSigned": True, "isBigEndian": False},
    }
    if target:
        start["translateToLanguage"] = target
    async with websockets.connect(URL, subprotocols=["apikey." + key], open_timeout=10, close_timeout=3) as ws:
        await ws.send(json.dumps(start))
        sender = asyncio.create_task(send_recording(ws, pcm))
        receiver = asyncio.create_task(receive(ws))
        try:
            await asyncio.gather(sender, receiver)
        finally:
            sender.cancel()
            receiver.cancel()
            await asyncio.gather(sender, receiver, return_exceptions=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=SAMPLE)
    parser.add_argument("--language", type=str.strip, default="Telugu")
    parser.add_argument("--translate-to", type=str.strip)
    args = parser.parse_args()
    if not args.language or args.translate_to in ("", "Auto", args.language):
        parser.error("Choose a spoken language and a different translation target.")
    key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set BHASHINI_API_KEY before streaming.")
    try:
        audio = read_pcm(args.file)
        asyncio.run(asyncio.wait_for(stream(audio, args.language, args.translate_to, key), timeout=120))
    except (wave.Error, EOFError):
        raise SystemExit("Expected a valid PCM WAV.") from None
    except (KeyboardInterrupt, asyncio.CancelledError):
        raise SystemExit("Cancelled. Earlier results may be incomplete.") from None
    except (OSError, WebSocketException, ValueError, RuntimeError, asyncio.TimeoutError):
        raise SystemExit("Stream failed. Check the WAV, connection and API access before retrying.") from None
