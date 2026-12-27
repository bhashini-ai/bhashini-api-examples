# Bhashini.ai API examples

Translate text, change its script, read a scanned page or work with speech
using Bhashini.ai. Start with [one-time setup](#get-started), then pick a
task below. For a first request without any files, try [translating one
word](#translate-or-transliterate) or [making an MP3](#make-your-first-mp3).

## REST or WebSocket?

Use **REST** when you have the whole input and want one result. Use a
**WebSocket** when you want to send or receive audio as it becomes available.

| I want to... | API | Example |
| --- | --- | --- |
| Translate a sentence into another language | REST | [Translation](python/translation/translate.py) |
| Translate several sentences in one request | REST | [Batch translation](#translate-several-texts-at-once) |
| Translate an HTML, Word or text-based PDF file | REST | [Document translation](#translate-a-document) |
| Write the same words in another script | REST | [Transliteration](python/transliteration/transliterate.py) |
| Read printed text from a PDF or JPEG | REST | [Optical character recognition (OCR)](python/ocr/ocr.py) |
| Turn saved OCR results into a searchable PDF | REST | [Searchable text PDF](#create-a-searchable-pdf-from-ocr-results) |
| Read a paragraph aloud and save one MP3 | REST | [Text to speech](python/tts/simple_tts.py) |
| Type in one language and hear another | REST | [Translate and speak](#translate-text-and-save-the-speech) |
| Transcribe a recording | REST | [Speech to text](python/stt/ASRClient.py) |
| Transcribe several files concurrently | REST | [Async Python client](python/stt/ASRClientAsync.py) |
| Receive audio before the entire text has been spoken | WebSocket | [Streaming text to speech](python/tts/websocket_tts.py) |
| See a live transcript and its translation together | WebSocket | [Live microphone translation](#translate-as-you-speak) |
| See words appear while I speak | WebSocket | [Browser demo](#try-live-dictation) or [Python microphone client](python/stt/MicrophoneStreamingClient.py) |

**TTS** means text to speech. **STT** and **ASR** (automatic speech recognition)
both mean speech to text. For other services and request fields, browse the
[REST API reference](https://tts.bhashini.ai/openapi/ui/).

## Get started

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

All Python examples read `BHASHINI_API_KEY` from the current shell.
Use the full key as issued, without an `apikey.` prefix. In a new terminal,
activate the virtual environment and repeat the key prompt. Keep the key
out of source files, command arguments, URLs, logs and public browser code.

Run the commands below from the repository root. The Python REST examples
send the key in the `X-API-KEY` header.

## Translate or transliterate

Try the Hindi word **पानी** (water) both ways. The two examples use the same
text and target, but answer different questions.

### Translation: what does it mean in Kannada?

```bash
python python/translation/translate.py --text "पानी" --source Hindi --target Kannada
```

Expect the Kannada word for water, such as **ನೀರು**. Use **language names**
for both options, for example `English`, `Hindi` or `Kannada`.
[translate.py](python/translation/translate.py) posts `inputText`,
`inputLanguage` and `outputLanguage` as JSON to `https://tts.bhashini.ai/v1/translate`.

### Transliteration: how do I write the same sound in Kannada script?

```bash
python python/transliteration/transliterate.py --text "पानी" --source Devanagari --target Kannada
```

Expect **ಪಾನೀ**, which still sounds like the Hindi word. Use **script names**:
Hindi is written in `Devanagari`, so that is the source here.
[transliterate.py](python/transliteration/transliterate.py) posts `inputText`,
`inputScript` and `outputScript` as JSON to `https://tts.bhashini.ai/v1/transliterate`.
Both APIs return plain text, not JSON.

## Translate several texts at once

Repeat `--text` for each item. For example, translate two menu labels from
English into Hindi:

```bash
python python/translation/translate_batch.py --source English --target Hindi \
  --text "Water" --text "Milk"
```

[translate_batch.py](python/translation/translate_batch.py) sends one JSON
array to `/v1/translate/batch` and prints the numbered results from
`translatedSentences` in input order. If a translation is empty, the script
keeps the successful results, reports the missing item number and exits
with an error. Retry only the missing items.

## Translate a document

Choose a short document you have permission to upload. For a PDF, try
selecting a sentence first. If the pages are just scanned images, start
with [OCR](#read-a-scanned-page) instead.

```bash
python python/translation/translate_document.py "notice.docx" \
  --source English --target Hindi --output "notice-hi.docx"
```

[translate_document.py](python/translation/translate_document.py) sends
`file`, `inputLanguage` and `outputLanguage` as multipart form fields to
`/v1/translate/document`. Open the new file to review the translation.
Use the same format for input and output: HTML, DOC, DOCX or PDF. The
service builds a new PDF from translated text, so its layout can differ
from the original.

For both batch and document translation, use `--source Auto` if you need
language detection. Always specify the target language.

## Read a scanned page

Choose a short PDF or JPEG that you have permission to upload. Replace
`scan.pdf` with your file path. No sample document is included.

```bash
python python/ocr/ocr.py "scan.pdf"
```

[ocr.py](python/ocr/ocr.py) uploads the document to
`https://tts.bhashini.ai/v1/ocr` as a multipart field named `file`.
It reads the recognized words from the XML response and prints the text
in line order, with a blank line between pages. The XML parser uses Python
3.8 or newer.

If you want a searchable PDF or need layout information, run this **instead**
to save the original XML. Choose a new filename: `>` replaces an existing
file. Each OCR run uploads the scan again and can use credits for each page.

```bash
python python/ocr/ocr.py "scan.pdf" --xml > scan.xml
```

## Create a searchable PDF from OCR results

If you already have the XML from [the OCR step](#read-a-scanned-page),
start here. You don't need the original scan or another OCR run.

```bash
python python/ocr/text_pdf.py "scan.xml" --output "searchable.pdf"
```

[text_pdf.py](python/ocr/text_pdf.py) posts the saved XML directly to
`/v1/ocr/text-pdf`. The service uses the recognized words and their positions
to create a new text PDF, not a copy of the scanned images. Open
`searchable.pdf` and try searching for a word or copying a sentence.

Both file-producing scripts check `--output` before sending the request.
Choose a new filename in an existing folder. Neither script overwrites files.

## Make your first MP3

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

## Translate text and save the speech

Suppose you have a Kannada greeting and want an English recording. You can
do both steps in one request:

```bash
python python/tts/translate_and_synthesize.py \
  --text "ನಮಸ್ಕಾರ. ನೀವು ಹೇಗಿದ್ದೀರಿ?" --source Kannada --target English \
  --voice Female1 --output greeting-en.mp3
```

Open `greeting-en.mp3` and listen for the greeting in English. Choose a new
filename each time. The [example](python/tts/translate_and_synthesize.py)
sends the original `language`, `translateToLanguage` and `voiceName` with the
text to `/v1/synthesize`. Choose a voice available in both languages.
The response contains audio, not the translated text. **Translation and
speech synthesis are metered separately**, even though this is one request.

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
it does not play them automatically. Use an empty working directory for each
run or move previous chunks first: numbering restarts at zero.

For slower speech in WAV files, add `--speech-rate` and `--encoding`:

```bash
python python/tts/websocket_tts.py --text "Welcome to Bengaluru." \
  --lang English --voice Female1 --encoding WAV --speech-rate 0.85
```

| Encoding | Saved files | When to use it |
| --- | --- | --- |
| `MP3` (default) | `chunk_0.mp3`, ... | Small files for listening |
| `WAV` | `chunk_0.wav`, ... | Audio editors and players that need a file header |
| `LINEAR16` | `chunk_0.pcm`, ... | Raw 16-bit samples for an audio pipeline that knows the voice's sample rate |

The speech rate defaults to `1.0`. Try `1.25` for faster speech.
Press **Ctrl+C** to request cancellation. The client sends `Stop` if still
connected and keeps chunks it already saved. An error or an interrupted
connection ends the run without automatically submitting another request.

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
add `--language Hindi` if you speak Hindi instead.

```bash
python python/stt/MicrophoneStreamingClient.py
```

Speak into the microphone and watch the terminal for transcript messages.
Press **Ctrl+C** to stop.

### Translate as you speak

To see both the original words and a translation, use the same microphone
client with `--translate-to`:

```bash
python -m pip install websockets pyaudio
python python/stt/MicrophoneStreamingClient.py --language Kannada --translate-to English
```

Say **ನಮಸ್ಕಾರ** and pause. An example of the terminal output:

```text
Kannada: ನಮಸ್ಕಾರ  |  English: Hello
```

The client sends `translateToLanguage` in the `start` message. Both
`transcript` and `translatedTranscript` come back on the same connection.
The current line updates as you speak. Pause to let it settle before
pressing **Ctrl+C**. When output is redirected, only final transcript pairs
are printed, not interim guesses.

This example displays text; it does not speak the translation. Translation
can use credits in addition to transcription. Omit `--translate-to` for
dictation alone.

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
| HTTP 400 | Check the language or script names and their capitalization. For speech, check the voice or spoken language. For OCR, check that the file is a readable PDF or JPEG. |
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
