# Speech to text with Python

Choose a recording for REST or speak into your microphone for WebSocket.
Follow [Set up Python](../../README.md#2-set-up-python) to activate the virtual
environment and set `BHASHINI_API_KEY`. All three examples read it from
the current terminal. Run the commands below from the repository root.
Live requests can use credits.

## Transcribe recordings

Install FFmpeg with Opus support and check `ffmpeg -version`.
On Ubuntu, use `sudo apt install ffmpeg`. The clients call FFmpeg directly.

Supply your own recordings in the repository root or change the filenames and
spoken languages at the bottom of the scripts. No sample recordings are included.

### One file

[ASRClient.py](ASRClient.py) expects `kn_sample.wav` in Kannada and prints
the transcription returned by `/v1/asr`.

```bash
python -m pip install soundfile librosa requests
python python/stt/ASRClient.py
```

### Several files at once

[ASRClientAsync.py](ASRClientAsync.py) sends three requests concurrently:
`te_sample.wav` (Telugu), `hi_sample.wav` (Hindi) and `kn_sample.wav` (Kannada).
It prints the results in the order listed.

```bash
python -m pip install soundfile librosa httpx
python python/stt/ASRClientAsync.py
```

## Transcribe your microphone

[MicrophoneStreamingClient.py](MicrophoneStreamingClient.py) streams microphone
audio directly without FFmpeg. It defaults to Kannada. To switch languages,
add `--language Hindi`, for example. PyAudio may require PortAudio.

```bash
python -m pip install websockets pyaudio
python python/stt/MicrophoneStreamingClient.py
```

Speak a sentence and watch the terminal for transcription messages.
Press **Ctrl+C** to stop.

## See a translation alongside the transcript

```bash
python python/stt/MicrophoneStreamingClient.py --language Kannada --translate-to English
```

Speak in Kannada and pause. The microphone client displays the Kannada
transcript and English translation together. Both come from the same
WebSocket stream. Translation can use additional credits; omit
`--translate-to` to transcribe only. See [example output](../../README.md#translate-as-you-speak).
