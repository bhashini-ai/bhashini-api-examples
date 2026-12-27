import argparse
import io
import os
from pathlib import Path
import subprocess
import asyncio
import soundfile as sf
import librosa
import httpx

class ASRClientAsync:
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=60.0)

    async def prepare_audio(self, input_path: str, target_sr: int = 16000) -> io.BytesIO:
        # 1. Load audio
        audio, sr = sf.read(input_path, dtype="int16", always_2d=False)

        # Stereo → mono
        if audio.ndim > 1:
            audio = audio.mean(axis=1).astype("int16")

        # 2. Resample
        if sr != target_sr:
            audio = librosa.resample(audio.astype(float), orig_sr=sr, target_sr=target_sr)
            audio = audio.astype("int16")

        # 3. Write WAV to memory buffer
        wav_buf = io.BytesIO()
        sf.write(wav_buf, audio, target_sr, format="WAV", subtype="PCM_16")
        wav_buf.seek(0)

        # 4. Run ffmpeg in-memory to encode to Opus (via subprocess)
        process = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", "pipe:0",
            "-c:a", "libopus", "-b:a", "16k",
            "-f", "ogg", "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        opus_data, err = await process.communicate(input=wav_buf.read())
        if process.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {err.decode()}")

        opus_buf = io.BytesIO(opus_data)
        opus_buf.seek(0)
        return opus_buf

    async def transcribe(self, input_path: str, language: str):
        opus_buf = await self.prepare_audio(input_path)

        files = {
            "file": ("audio.opus", opus_buf, "audio/ogg"),
        }
        data = {
            "language": language,
        }
        headers = {
            "X-API-KEY": self.api_key,
        }

        url = f"{self.api_url}/v1/asr"
        resp = await self.client.post(url, headers=headers, files=files, data=data)
        resp.raise_for_status()
        return resp.json()

    async def aclose(self):
        await self.client.aclose()


# -------------------
# Example usage
# -------------------
async def main(recordings=None):
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    if not recordings:
        samples = Path(__file__).resolve().parents[2] / "samples/audio"
        recordings = [(language, samples / (language.lower() + ".wav"))
                      for language in ("Telugu", "Hindi", "Kannada")]
    for language, path in recordings:
        if not language.strip() or not Path(path).is_file() or not Path(path).stat().st_size:
            raise SystemExit("Check each language and recording before uploading.")

    client = ASRClientAsync(api_url="https://tts.bhashini.ai", api_key=api_key)
    try:
        # Limit concurrent uploads even when the caller supplies a long list.
        for start in range(0, len(recordings), 3):
            batch = recordings[start:start + 3]
            results = await asyncio.gather(*(client.transcribe(str(path), language)
                                             for language, path in batch), return_exceptions=True)
            for i, result in enumerate(results, start=start + 1):
                print(f"Result {i}:", "Failed" if isinstance(result, Exception) else result)
            if any(isinstance(result, Exception) for result in results):
                raise SystemExit("A recording failed. Check the numbered results before retrying.")
    finally:
        await client.aclose()



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcribe up to three recordings concurrently.")
    parser.add_argument("--recording", nargs=2, action="append", metavar=("LANGUAGE", "FILE"),
                        help="Repeat per recording; defaults to three bundled examples")
    asyncio.run(main(parser.parse_args().recording))

