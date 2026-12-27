import asyncio
import json
import os
import websockets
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

    print("🎤 Microphone streaming started (Ctrl+C to stop)")

    try:
        while True:
            data = stream.read(FRAMES_PER_BUFFER, exception_on_overflow=False)
            await ws.send(data)
            await asyncio.sleep(FRAME_DURATION_MS / 1000.0)
    except asyncio.CancelledError:
        pass
    finally:
        stream.stop_stream()
        stream.close()
        print("🎤 Microphone stopped")


async def receive_messages(ws):
    async for msg in ws:
        try:
            payload = json.loads(msg)
            print("⬅️ ", payload)
        except Exception:
            print("⬅️ Raw:", msg)


async def main():
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    async with websockets.connect(WS_URL, max_size=None, subprotocols=[f"apikey.{api_key}"]) as ws:
        # ---- START control message ----
        start_msg = {
            "event": "start",
            "language": "Kannada",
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

        await ws.send(json.dumps(start_msg))
        print("➡️ Sent START")

        audio = pyaudio.PyAudio()
        mic_task = asyncio.create_task(stream_microphone(ws, audio))
        recv_task = asyncio.create_task(receive_messages(ws))

        try:
            await asyncio.gather(mic_task, recv_task)
        except KeyboardInterrupt:
            print("\n🛑 Stopping...")
        finally:
            mic_task.cancel()
            await asyncio.gather(mic_task, return_exceptions=True)
            audio.terminate()
            await ws.send(json.dumps({"event": "finalize"}))
            print("➡️ Sent FINALIZE")
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
