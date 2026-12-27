# Text to speech with Python

Use REST for a complete MP3 or WebSocket for audio in chunks.
Follow [Set up Python](../../README.md#2-set-up-python) to activate your
virtual environment and set `BHASHINI_API_KEY`. All examples read it from
the current terminal. Do not put a key in source code or command arguments.

In PowerShell 7.1 or later, use a masked prompt for the current session:

```powershell
$env:BHASHINI_API_KEY = Read-Host "Bhashini.ai API key" -MaskInput
```

Run these commands from the repository root. Live requests can use credits.

## Save one MP3

```bash
python -m pip install requests
python python/tts/simple_tts.py
```

Open `tts_output.mp3` in the directory where you ran the command.
[The REST example](simple_tts.py) sends Hindi text to `/v1/synthesize`.
Change `text`, `lang` and `voice` near the bottom to try another sentence.
Choose a voice that supports your language.

## Translate and speak in one request

Use [translate_and_synthesize.py](translate_and_synthesize.py) to turn
Kannada text into English speech. Choose a new output filename and a voice
available in both languages.

```bash
python python/tts/translate_and_synthesize.py --text "ನಮಸ್ಕಾರ" \
  --source Kannada --target English --voice Female1 --output hello-en.mp3
```

Listen to `hello-en.mp3`. The API returns the MP3, not the translation as
text. Both translation and synthesis can use credits.

## Receive audio as it is generated

```bash
python -m pip install websockets
python python/tts/websocket_tts.py --text "नमस्ते। आपका स्वागत है।" --lang Hindi --voice hi-f1
```

[The WebSocket example](websocket_tts.py) saves `chunk_0.mp3`,
`chunk_1.mp3` and so on. Play the files in numeric order.
Move earlier chunks before repeating the example. The default style is
`Neutral`. Add `--encoding WAV --speech-rate 1.25` for faster speech in WAV
files, or `--encoding LINEAR16` for raw PCM. Press **Ctrl+C** to cancel;
saved chunks remain on disk. See [streaming options](../../README.md#receive-speech-in-chunks).

[Apache License 2.0](../../LICENSE)
