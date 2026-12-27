# Backend commands, languages and voices

[Start here](README.md#get-started) to create an API key and try your first
request. Use this page to look up [language and script names](#languages-and-scripts),
[voices and styles](#voices-and-styles) or [setup checks](#setup-checks).
See the [REST API reference](https://tts.bhashini.ai/openapi/ui/) for request fields.
For coding agents and offline validation, use the [machine-readable contracts](contracts/README.md).

## Backend commands

Start with [Node.js](nodejs/README.md), [Java](java/README.md),
[C#](dotnet/README.md), [PHP](php/README.md) or [Go](go/README.md).
Replace the last word in the first translation
command with a task below. **Every task works with no extra arguments.**
To supply your own input, add the arguments shown in brackets, without
typing the brackets. Run from the repository root and move old outputs
first. Examples are for short recordings and small documents held in memory.

| REST task | Default input | Result |
| --- | --- | --- |
| `translate [json]` | [English sentence about Chandrayaan-3](samples/requests/translate.json) | Hindi text |
| `batch [json]` | [Two English sentences about Chandrayaan-3 and the Moon](samples/requests/batch.json) | Hindi translations in input order |
| `transliterate [json]` | [हमने दूरबीन से चाँद देखा।](samples/requests/transliterate.json) | Hindi in Kannada script |
| `document [file source target]` | English HTML to Hindi | `translated.html` (or matching DOCX/PDF extension) |
| `tts [json]` | [Kannada, TTS v3](samples/requests/tts.json) | `tts.mp3` |
| `translate-speak [json]` | [Kannada to English, TTS v2](samples/requests/translate-speak.json) | `translate-speak.mp3` |
| `asr [file language]` | Telugu WAV | Transcript text from WAV or MP3 |
| `ocr [file]` | JPEG of a library notice | `notice.xml` from a JPEG or PDF |
| `pdf [file]` | Example OCR XML | `searchable.pdf` |

For a different sentence, use a local copy of the linked JSON file. Edit
the text and [language or script](#languages-and-scripts), then pass the file
path, not the JSON string. For example, `node nodejs/example.mjs tts my-voice.json`.
Use `pdf notice.xml` to convert your saved OCR result without running OCR again.

### Translation or transliteration?

The `batch` example sends both sentences in one request. The API returns
one translation per sentence, in the same order. Example results:

| English input | Hindi translation |
| --- | --- |
| We watched the launch of Chandrayaan-3 at school. | हमने स्कूल में चंद्रयान-3 का प्रक्षेपण देखा। |
| We saw the Moon through a telescope. | हमने दूरबीन से चाँद देखा। |

The `transliterate` example uses the second Hindi sentence as its input.
Compare the two ways to present that sentence to a Kannada reader:

- **Transliteration** keeps the Hindi words and writes them in Kannada script: **ಹಮನೇ ದೂರಬೀನ ಸೇ ಚಾಁದ ದೇಖಾ।**
- **Translation** expresses the meaning in Kannada: **ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು.**

Both examples include their own input, so you can run either independently.

### Hear the sentence in Kannada or English

Both speech examples start with the Kannada translation:

> ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು.

- `tts` reads the sentence aloud in Kannada and saves `tts.mp3`.
- `translate-speak` translates it into English and saves the spoken translation in `translate-speak.mp3`. Listen for a sentence like “We saw the Moon through a telescope.”

You can run either example on its own. Translation and synthesis are metered
separately for `translate-speak`.

### Speech recognition

For a recording, send `file` and `language` as multipart fields to
`POST /v1/asr` and read the JSON `text` field. For live results, use
`/stt/stream`. Neither request needs a model or transcription mode.

### Live audio

Use Node.js, Java, .NET or Go for these commands. PHP covers REST only.

| WebSocket task | What happens |
| --- | --- |
| `stream-tts [json encoding]` | Sends the same input as `tts` and writes numbered files in a new `chunks/` folder. Use `MP3` (default), `WAV` or raw `LINEAR16` PCM. |
| `stream-stt [file language target]` | Streams the [Telugu sample](samples/audio/telugu.wav) and prints interim and final text. Supply a target for translation, billed separately. |

For translated audio, try `stream-tts samples/requests/translate-speak.json MP3`.
The client wraps your JSON in a `Synthesize` event and waits for `done`.
Play chunks in numeric order. Do not concatenate WAV headers.

For transcription, supply a **16 kHz mono PCM16 WAV, up to 30 seconds**.
These examples treat the file as a single utterance. They send one second
of raw samples per packet, then `stop`, and wait for `isFinal: true`.
Interim text replaces the previous guess. Use REST `asr` for the bundled
48 kHz recordings. For ongoing microphone input, see [speech detection](python/stt/README.md#transcribe-your-microphone).

These examples issue one request per run. A timeout, missing final result
or disconnected socket can leave partial output. Check [usage](https://app.bhashini.ai/billing)
before retrying. In an application, reuse your HTTP client and propagate cancellation.

## Languages and scripts

Bhashini.ai supports **22 Indian languages plus English**. Use the exact
capitalization below. Individual services and speech models can support
different subsets. A language need not have its own native voice in the catalog.

- **Language** describes what is spoken or written. Use it for translation,
  transcription and speech synthesis.
- **Script** describes how words are written. Use it for transliteration.
  In the [sentence comparison](#translation-or-transliteration), the Python
  translation command uses `--source Hindi` and the transliteration command
  uses `--source Devanagari`.

| Language value | Script value |
| --- | --- |
| `Assamese` | `Bengali` |
| `Bengali` | `Bengali` |
| `Bodo` | `Devanagari` |
| `Dogri` | `Devanagari` |
| `English` | `English` |
| `Gujarati` | `Gujarati` |
| `Hindi` | `Devanagari` |
| `Kannada` | `Kannada` |
| `Kashmiri` | `Devanagari` |
| `Konkani` | `Devanagari` |
| `Maithili` | `Devanagari` |
| `Malayalam` | `Malayalam` |
| `Manipuri` | `Meitei` |
| `Marathi` | `Devanagari` |
| `Nepali` | `Devanagari` |
| `Odia` | `Odia` |
| `Punjabi` | `Gurmukhi` |
| `Sanskrit` | `Devanagari` |
| `Santali` | `OlChiki` |
| `Sindhi` | `Devanagari` |
| `Tamil` | `Tamil` |
| `Telugu` | `Telugu` |
| `Urdu` | `Urdu` |

**Alternate scripts:** For Kashmiri or Sindhi in Arabic script, use the
language value `Kashmiri_Arabic` or `Sindhi_Arabic` and the script value
`Urdu`. For Manipuri in Bengali script, use `Manipuri_Bengali` and `Bengali`.
These values select a different writing system for the same language.

**Additional language values:** `Bhojpuri`, `Chhattisgarhi` and `Magahi`
also appear in the language selector. All three use `Devanagari`.

For [translation](python/translation/README.md), `Auto` can detect the source
language, not the target. Choose an explicit source for short words.
For [transliteration](python/transliteration/README.md), use the script
column. Not every pair of scripts supports conversion in both directions.

## Voices and styles

What should you pass to `--voice` (or `voiceName` in JSON)?

- **[TTS v1 voices](#tts-v1-voices)** use names such as `Female1` and `Male1`.
  The language determines which speaker you hear.
- **[TTS v2 and v3 voices](#tts-v2-and-v3-voices)** share a catalog of voice IDs such as `kn-f1`.
  Choose a speaker and a style listed for that voice.

### Choose a speech model

The `v1` in `/v1/synthesize` is the API version, not the speech model.
For Node.js, Java, .NET, PHP and Go, set `"ttsModelType": "TTS v2"` or
`"ttsModelType": "TTS v3"` in your [request file](samples/requests/tts.json).
Both use the same catalog. For TTS v1, use a name like `Female1` in a
supported language with `Neutral` and omit `ttsModelType`.
For Python:
Use [`--model v2` or `--model v3`](python/tts/README.md#choose-tts-v2-or-v3)
with a catalog ID. Both models use the same endpoints.

| Python option | REST JSON field | WebSocket field in a `Synthesize` message |
| --- | --- | --- |
| `--model v2` | `ttsModelType`: `"TTS v2"` | `ttsInput.ttsModelType`: `"TTS v2"` |
| `--model v3` | `ttsModelType`: `"TTS v3"` | `ttsInput.ttsModelType`: `"TTS v3"` |

For REST, put `ttsModelType` alongside `voiceName` in the request body.
For WebSocket, put both fields inside the `ttsInput` object, not in the URL.
Omitting `--model` leaves `ttsModelType` out of the request.

For example, to hear Kannada in a newsreader's tone with TTS v3:

```sh
python python/tts/websocket_tts.py --text "ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು." --lang Kannada --voice kn-f1 --style News --model v3
```

This [streaming example](python/tts/README.md#receive-audio-as-it-is-generated)
uses credits and writes MP3 chunks. In a JSON request, use `"voiceName": "kn-f1"`
and `"voiceStyle": "News"`. Use the ID, not the display name “Kannada Female 1”.

### TTS v2 and v3 voices

The 51 voices below are grouped by their catalog labels and supported styles.
In a voice ID, `f` means female and `m` means male. The number distinguishes
voices within the group.
For the English groups, use `English` as the language. For example,
`English-Kannada` describes the voice `en-kn-f1`, not a language value.
The app also offers non-English catalog voices across Indian languages.

**All 11** means `Neutral`, `News`, `Conversational`, `Book`, `Command`,
`Happy`, `Sad`, `Fear`, `Disgust`, `Anger` and `Surprise`.
The default is `Neutral`. **For `hi-m3`, specify `--style Conversational`**:
it is the only style for that voice.

| Voice group | Voice IDs | Supported styles |
| --- | --- | --- |
| English-Hindi | `en-hi-f2` | `Neutral`, `Conversational`, `Command` |
| English-Hindi | `en-hi-m1` | `Neutral`, `Book` |
| English-Kannada | `en-kn-f1` | `Neutral`, `Book` |
| English-Kannada | `en-kn-m1`, `en-kn-m2` | `Neutral`, `News`, `Book` |
| English-Konkani | `en-kok-f1`, `en-kok-f2`, `en-kok-m1`, `en-kok-m2` | `Neutral`, `Book` |
| English-Malayalam | `en-ml-f1`, `en-ml-m1` | `Neutral`, `Book` |
| English-Tamil | `en-ta-f1`, `en-ta-m1` | `Neutral`, `Book` |
| English-Telugu | `en-te-f1` | `Neutral` |
| Hindi | `hi-f1` | All 11 |
| Hindi | `hi-f2` | `Neutral`, `Book` |
| Hindi | `hi-f3` | `Neutral`, `News` |
| Hindi | `hi-m1` | `Neutral` |
| Hindi | `hi-m2` | `Neutral`, `Conversational`, `Book` |
| Hindi | `hi-m3` | `Conversational` |
| Kannada | `kn-f1`, `kn-m1` | All 11 |
| Kannada | `kn-f2` | `Neutral`, `Conversational`, `Book`, `Command`, `Happy`, `Sad`, `Fear`, `Disgust`, `Anger`, `Surprise` |
| Kannada | `kn-f3` | `Neutral`, `News`, `Book` |
| Kannada | `kn-f4` | `Neutral` |
| Kannada | `kn-f5`, `kn-m2` | `Neutral`, `Book` |
| Kannada | `kn-m3` | `Neutral`, `News`, `Conversational`, `Book` |
| Kannada | `kn-m4` | `Neutral`, `Conversational`, `Command`, `Happy`, `Sad`, `Fear`, `Disgust`, `Anger`, `Surprise` |
| Konkani | `kok-m1` | All 11 |
| Malayalam | `ml-m1` | All 11 |
| Malayalam | `ml-f1` | `Neutral`, `News`, `Book`, `Command`, `Happy`, `Sad`, `Fear`, `Disgust`, `Anger`, `Surprise` |
| Marathi | `mr-f1`, `mr-m1` | All 11 |
| Marathi | `mr-f2`, `mr-f4`, `mr-m2` | `Neutral`, `Book` |
| Marathi | `mr-f3`, `mr-f5`, `mr-f6`, `mr-m5`, `mr-m6` | `Neutral` |
| Marathi | `mr-m3`, `mr-m4` | `Neutral`, `News`, `Book` |
| Sanskrit | `sa-m1` | All 11 |
| Tamil | `tam-f1`, `tam-f2`, `tam-m1`, `tam-m2`, `tam-m3` | `Neutral`, `Conversational` |
| Tamil | `tam-m5` | `Neutral` |

### TTS v1 voices

`Female1` selects a different speaker in Kannada than it does in Hindi.
Even in Kannada, `Female1` and `kn-f1` are two different voices.
Use the default `Neutral` style with the names below.

For [translated speech](python/tts/README.md#translate-and-speak-in-one-request),
choose a name listed for both languages. For example, `Female1` works for
Kannada to English.

| Language | Female voices | Male voices |
| --- | --- | --- |
| English, Telugu | `Female1`, `Female2`, `Female3` | `Male1`, `Male2`, `Male3` |
| Hindi | `Female1`, `Female2` | `Male1`, `Male2` |
| Kannada | `Female1`, `Female2` | `Male1` |
| Bengali | `Female1` | `Male1`, `Male2` |
| Tamil, Malayalam | `Female1` | `Male1` |
| Marathi | `Female1` | `Male1`, `Male2` |

## Setup checks

Run from the repository root with the virtual environment active. Install
only what you need. Each row is independent.

| Python task or demo | Python packages | Also needed |
| --- | --- | --- |
| Translation, transliteration, OCR, MP3 synthesis, direct ASR | `python -m pip install requests` | No external audio tools |
| [Compressed or concurrent ASR](python/stt/README.md#compress-recordings-before-upload) | `python -m pip install -r python/stt/requirements.txt` | FFmpeg with libopus |
| [Streaming TTS](python/tts/README.md#receive-audio-as-it-is-generated) or [file streaming](python/stt/README.md#stream-a-recording) | `python -m pip install websockets` | No microphone |
| [Python microphone](python/stt/README.md#transcribe-your-microphone) | `python -m pip install websockets pyaudio` | Microphone and PortAudio |
| [Browser dictation](web-app/README.md#run-locally) | None | Local HTTP server and microphone |
| [Regression tests](tests/README.md) | None for Python unit tests | Separate cross-language setup |

- **Module not found:** run `python -m pip --version`. If the path isn't in
  `.venv`, [activate the environment](README.md#returning-to-the-examples)
  and install the missing package with that same Python.
- **PowerShell won't run Activate.ps1:** use `.\.venv\Scripts\python.exe`
  instead of `python` for each command, including `-m pip`. There is no need
  to change your execution policy.
- **Key not found:** check its presence without printing it:
  `python -c "import os; print(bool(os.getenv('BHASHINI_API_KEY', '').strip()))"`.
  `False` means [set the key again](README.md#3-set-the-key-for-this-terminal).
  `True` does not check validity or credit balance.
- **File not found:** run `git status` from the clone and check that your
  current directory contains `python` and `samples`. Quote paths with spaces.
- **Output exists:** choose a new `--output` or `--save-xml` filename.
  The basic MP3 and streaming clients reuse their filenames; move old
  output before repeating those examples.
- **Missing FFmpeg or unknown encoder:** check `ffmpeg -encoders` for
  `libopus`. For one WAV or MP3 use `--direct` instead.
- **PyAudio fails to install:** use the browser for dictation, or install
  PortAudio development files first (for example `brew install portaudio`
  with Homebrew or `sudo apt install portaudio19-dev` on Ubuntu).
- **No microphone input:** check device selection and OS permissions for
  the terminal or browser. Use the local HTTP URL, not a double-clicked file.
- **Stream stops:** check key expiry, connectivity, input options and
  [usage](https://app.bhashini.ai/billing). Saved chunks may be incomplete.
  Do not automatically replay the request.
