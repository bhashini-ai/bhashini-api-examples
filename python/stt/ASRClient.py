import argparse
import io
import os
from pathlib import Path
import subprocess
import requests

class ASRClient:
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key

    def prepare_audio(self, input_path: str, target_sr: int = 16000) -> io.BytesIO:
        # Only compressed uploads need the optional audio packages and FFmpeg.
        import soundfile as sf
        import librosa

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

        # 4. Run ffmpeg in-memory to encode to Ogg Opus
        opus_buf = io.BytesIO()
        process = subprocess.Popen(
            [
                "ffmpeg", "-y", "-i", "pipe:0",
                "-c:a", "libopus", "-b:a", "16k",
                "-f", "ogg", "pipe:1"
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        opus_data, err = process.communicate(input=wav_buf.read())
        if process.returncode != 0:
            raise RuntimeError(f"ffmpeg failed: {err.decode()}")

        opus_buf.write(opus_data)
        opus_buf.seek(0)

        return opus_buf

    def transcribe(self, input_path: str, language: str):
        opus_buf = self.prepare_audio(input_path)
        return self.upload(("audio.opus", opus_buf, "audio/ogg"), language)

    def transcribe_direct(self, path: Path, language: str):
        suffix = path.suffix.lower()
        formats = {".wav": "audio/wav", ".mp3": "audio/mpeg"}
        if suffix not in formats:
            raise SystemExit("Choose a WAV or MP3 file for direct upload.")
        with path.open("rb") as audio:
            return self.upload(("audio" + suffix, audio, formats[suffix]), language)

    def upload(self, file, language):
        files = {"file": file}
        data = {
            "language": language,
        }
        headers = {
            "X-API-KEY": self.api_key,
        }

        url = f"{self.api_url}/v1/asr"
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=120, allow_redirects=False)
        if 300 <= resp.status_code < 400:
            raise SystemExit("Unexpected redirect from the speech service.")
        resp.raise_for_status()
        return resp.json()


# -------------------
# Example usage
# -------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Transcribe a recording, optionally without compression.")
    parser.add_argument("file", nargs="?", type=Path, default=Path(__file__).resolve().parents[2] / "samples/audio/kannada.wav")
    parser.add_argument("--language", default="Kannada", help="Spoken language (default: Kannada)")
    parser.add_argument("--direct", action="store_true", help="Upload a WAV or MP3 without local conversion")
    args = parser.parse_args()
    api_key = os.getenv("BHASHINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set BHASHINI_API_KEY in your environment before running this example.")
    client = ASRClient(api_url="https://tts.bhashini.ai", api_key=api_key)
    if not args.file.is_file() or not args.file.stat().st_size or not args.language.strip():
        parser.error("Choose a nonempty recording and specify its spoken language.")
    if args.direct:
        result = client.transcribe_direct(args.file, args.language)
    else:
        result = client.transcribe(str(args.file), language=args.language)
    print("Transcription:", result)

