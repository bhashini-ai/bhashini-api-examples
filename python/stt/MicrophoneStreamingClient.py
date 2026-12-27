"""Transcribe microphone audio, optionally translating each utterance live."""

import argparse
import asyncio
import json
import os
import sys

import websockets
from websockets.exceptions import WebSocketException
import pyaudio

WS_URL = "wss://tts.bhashini.ai/stt/stream"

# Audio parameters (must match server expectations)
SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH = 2  # bytes (16-bit PCM)
FRAME_DURATION_MS = 128
FRAMES_PER_BUFFER = int(SAMPLE_RATE * FRAME_DURATION_MS / 1000)

async def stream_microphone(ws, audio):
    stream = audio.open(
        format=pyaudio.paInt16,
        channels=CHANNELS,
        rate=SAMPLE_RATE,
        input=True,
        frames_per_buffer=FRAMES_PER_BUFFER,
    )

    print("Microphone streaming started (Ctrl+C to stop)")

    try:
        while True:
            data = stream.read(FRAMES_PER_BUFFER, exception_on_overflow=False)
            await ws.send(data)
            # read() already waits for a frame. Yield without delaying the next one.
            await asyncio.sleep(0)
    finally:
        stream.stop_stream()
        stream.close()
        print("Microphone stopped")


async def receive_messages(ws, language, target):
    async for msg in ws:
        payload = json.loads(msg)
        if not isinstance(payload, dict) or "error" in payload:
            raise RuntimeError("Speech service error")
        if not target:
            print(payload)
        elif "transcript" in payload:
            translation = payload.get("translatedTranscript") or "(not available)"
            line = f"{language}: {payload['transcript']}  |  {target}: {translation}"
            # Interim messages replace the current utterance, not the previous final one.
            if sys.stdout.isatty():
                print("\r\033[2K" + line, end="\n" if payload.get("isFinal") else "", flush=True)
            elif payload.get("isFinal"):
                print(line, flush=True)


async def main(language="Kannada", target=None):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    async with websockets.connect(WS_URL, max_size=None, subprotocols=[f"apikey.{api_key}"]) as ws:
        # ---- START control message ----
        start_msg = {
            "event": "start",
            "language": language,
            "useVad": True,
            "inputEncoding": {
                "encoding": "linear16",
                "samplingRate": 16000,
                "bitsPerSample": 16,
                "numChannels": 1,
                "isSigned": True,
                "isBigEndian": False
            },
            "vadConfig": {
                "pStart": 0.6,
                "pauseMs": 400,
                "endMs": 1200
            },
            "interimIntervalMs": 200
        }

        if target:
            start_msg["translateToLanguage"] = target
        await ws.send(json.dumps(start_msg))

        audio = pyaudio.PyAudio()
        mic_task = asyncio.create_task(stream_microphone(ws, audio))
        recv_task = asyncio.create_task(receive_messages(ws, language, target))

        try:
            # A server close or error must stop the microphone, too.
            done, _ = await asyncio.wait((mic_task, recv_task), return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        except asyncio.CancelledError:
            mic_task.cancel()
            await asyncio.gather(mic_task, return_exceptions=True)
            # Flush the last utterance while the receiver is still listening.
            await asyncio.wait_for(ws.send(json.dumps({"event": "stop"})), timeout=2)
            await asyncio.wait((recv_task,), timeout=2)
            raise
        finally:
            mic_task.cancel()
            recv_task.cancel()
            await asyncio.gather(mic_task, recv_task, return_exceptions=True)
            audio.terminate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", default="Kannada", type=str.strip, help="Spoken language (default: Kannada)")
    parser.add_argument("--translate-to", type=str.strip, help="Optional target language, e.g. English")
    args, unknown = parser.parse_known_args()
    if unknown:
        parser.error("Unexpected arguments. Use --help and set BHASHINI_API_KEY in your environment.")
    if not args.language or args.translate_to in ("", "Auto", args.language):
        parser.error("Provide a spoken language and, for translation, a different target language.")
    try:
        asyncio.run(main(args.language, args.translate_to))
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    except (OSError, WebSocketException, RuntimeError, ValueError, asyncio.TimeoutError):
        raise SystemExit("Speech stream failed. Check your microphone, connection, languages and API access.") from None
