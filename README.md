# Bhashini.ai API examples

Turn text into speech or speech into text with Python and JavaScript.
If this is your first visit, [make an MP3](#make-your-first-mp3) and then
[transcribe it](#turn-the-mp3-back-into-text). You can try both directions
without a microphone or a sample recording.

## REST or WebSocket?

Use **REST** when you have the whole input and want one result. Use a
**WebSocket** when you want to send or receive audio as it becomes available.

| I want to... | API | Example |
| --- | --- | --- |
| Read a paragraph aloud and save one MP3 | REST | [Text to speech](python/tts/simple_tts.py) |
| Transcribe a recording | REST | [Speech to text](python/stt/ASRClient.py) |
| Transcribe several files concurrently | REST | [Async Python client](python/stt/ASRClientAsync.py) |
| Receive audio before the entire text has been spoken | WebSocket | [Streaming text to speech](python/tts/websocket_tts.py) |
| See words appear while I speak | WebSocket | [Browser demo](#try-live-dictation) or [Python microphone client](python/stt/MicrophoneStreamingClient.py) |

**TTS** means text to speech. **STT** and **ASR** (automatic speech recognition)
both mean speech to text. For other services and request fields, browse the
[REST API reference](https://tts.bhashini.ai/openapi/ui/).

## Make your first MP3

### 1. Get an API key

Sign in to [API Keys](https://app.bhashini.ai/my-api), give the key a name,
choose an expiry and select **Create API key**. Save the full key before
selecting **I have saved it**. You cannot display it again.

Creating a key requires an [API-enabled plan](https://app.bhashini.ai/plans).
These examples call the live service and can use credits. Start with short
samples and check [Billing & usage](https://app.bhashini.ai/billing).

### 2. Set up Python

Use Python 3 and Git. The commands below use Bash on macOS or Linux.
Run them in the same terminal, starting from the directory where you keep projects.

```bash
git clone https://github.com/bhashini-ai/bhashini-api-examples.git
cd bhashini-api-examples
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

Paste your key at the prompt. It won't appear on screen or in the command history.

```bash
read -rsp 'Bhashini.ai API key: ' BHASHINI_API_KEY
printf '\n'
export BHASHINI_API_KEY
```

All five Python examples read `BHASHINI_API_KEY` from the current shell.
Use the full key as issued, without an `apikey.` prefix. In a new terminal,
activate the virtual environment and repeat the key prompt. Keep the key
out of source files, command arguments, URLs, logs and public browser code.

### 3. Generate speech

From the repository root, run:

```bash
python python/tts/simple_tts.py
```

Look for **Audio written to tts_output.mp3**. Open that file in your audio
player. You should hear a Hindi paragraph about the solar system.

[The script](python/tts/simple_tts.py) sends a JSON request to
`POST https://tts.bhashini.ai/v1/synthesize` with your key in the
`X-API-KEY` header. The response is MP3 audio, not JSON.
To try your own sentence, change `text` near the bottom of the script.
Choose a matching `lang` and `voice` if you change languages. Running it
again replaces the previous MP3.

## Turn the MP3 back into text

Send the file you just made to `POST https://tts.bhashini.ai/v1/asr`.
Unlike the synthesis request, this one uploads a file and its spoken language
as multipart form fields. No additional Python packages are needed.

```bash
python - <<'PY'
import os
import requests

with open("tts_output.mp3", "rb") as audio:
    response = requests.post(
        "https://tts.bhashini.ai/v1/asr",
        headers={"X-API-KEY": os.environ["BHASHINI_API_KEY"]},
        files={"file": ("tts_output.mp3", audio, "audio/mpeg")},
        data={"language": "Hindi"},
        timeout=120,
    )
response.raise_for_status()
print(response.json()["text"])
PY
```

Compare the printed transcript with the original Hindi text. Punctuation
and spelling may differ. For your own recordings, the [Python STT clients](python/stt/)
also show how to convert audio to mono and compress it with FFmpeg before
uploading. Their sample filenames are placeholders; supply your own files.

## Receive speech in chunks

Run the [WebSocket client](python/tts/websocket_tts.py) in the same terminal.
It reads the same environment variable as the REST example.

```bash
python -m pip install websockets
python python/tts/websocket_tts.py --text "नमस्ते। आपका स्वागत है।" --lang Hindi --voice hi-f1
```

The client connects to `wss://tts.bhashini.ai/stream/tts` and sends a
`Synthesize` message. It saves each binary audio message as `chunk_0.mp3`,
`chunk_1.mp3` and so on. Play the files in numeric order. The `done` event
means the server has finished sending audio. The example saves the chunks;
it does not play them automatically.

## Try live dictation

The [browser demo](web-app/README.md) accepts both new `bha_v1_` keys and
existing 32-character keys. Paste the full key exactly as issued, including
the dot in a new key. The client adds the `apikey.` prefix for you.

### Browser

Serve the demo locally from the repository root. No Node.js build is needed.

```bash
python -m http.server 8080 --bind 127.0.0.1 --directory web-app
```

Open [the local demo](http://127.0.0.1:8080), enter your key, select the
language you will speak and click **Start voice input**. Allow microphone
access, say a short sentence and pause. Click **Stop** when finished.
Press **Ctrl+C** in the terminal to stop the local server.

### Python

Install `websockets` and `pyaudio` with `python -m pip install websockets pyaudio`.
PyAudio may also require PortAudio on your system. The
[microphone example](python/stt/MicrophoneStreamingClient.py) expects Kannada;
change `language` in the start message if you speak another language.

```bash
python python/stt/MicrophoneStreamingClient.py
```

Speak into the microphone and watch the terminal for transcript messages.
Press **Ctrl+C** to stop.

### How streaming works

Both speech WebSocket endpoints use `apikey.<your-full-key>` as the
WebSocket subprotocol instead of the REST header. For dictation, the
[JavaScript client](web-app/streaming-speech-client.js) connects to
`wss://tts.bhashini.ai/stt/stream`, sends a `start` message and streams
16 kHz mono PCM16 audio. Interim text can change as you speak. Replace it
with the final `transcript` when `isFinal` is true, rather than appending
every partial result.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Set BHASHINI_API_KEY | Repeat the [key prompt](#2-set-up-python) in the terminal where you run Python. The WebSocket client no longer accepts `--api-key`. |
| HTTP 401 | Check that you used the full, unexpired key, not its masked identifier. Repeat the key prompt in a new terminal. |
| HTTP 400 | For synthesis, check the language, voice and text. For transcription, check the file and spoken language. |
| Python cannot find a module or the MP3 | Return to the repository root and activate `.venv`. Check that the first script wrote `tts_output.mp3` there. |
| The microphone does not start | Open the local HTTP address rather than double-clicking the HTML file. Check microphone permissions and the selected input device. |

When finished, run `unset BHASHINI_API_KEY` and `deactivate`. Revoke any
temporary key you no longer need in [API Keys](https://app.bhashini.ai/my-api).

## Check the examples offline

From the repository root, run the Python tests with the standard library.
They use synthetic keys and mock the API, audio processing and microphone.
No credits, installed speech packages or real credentials are needed.

```bash
python3 -B -m unittest discover -s tests
```

See the [browser demo tests](web-app/README.md#run-the-offline-tests) for JavaScript.

[Apache License 2.0](LICENSE)
