# Languages, voices and setup checks

[Start here](README.md#get-started) to create an API key and try your first
request. This page lists example values, not a guarantee that every engine
supports every combination. For request fields see the [REST API reference](https://tts.bhashini.ai/openapi/ui/).

## Languages and scripts

Use the names exactly as written, including capitalization. For translation,
speech synthesis and transcription, use a **language**. For transliteration,
use a **script**. Hindi and Marathi, for example, share a script.

| Language | Script |
| --- | --- |
| Hindi, Marathi | `Devanagari` |
| Kannada | `Kannada` |
| Telugu | `Telugu` |
| Tamil | `Tamil` |
| Malayalam | `Malayalam` |
| Bengali | `Bengali` |

For English text translation use `English`. Use `Auto` as a translation
**source**, not a target. Start with an explicit language for short words.
See [translation](python/translation/README.md) and [transliteration](python/transliteration/README.md)
for the difference between translating a word and rewriting its sounds.

## Voices and styles

Start with `Female1` or `Male1` and the default `Neutral` style. These are
the built-in voice names configured for the following languages:

| Language | Female voices | Male voices |
| --- | --- | --- |
| English, Telugu | Female1, Female2, Female3 | Male1, Male2, Male3 |
| Hindi | Female1, Female2 | Male1, Male2 |
| Kannada | Female1, Female2 | Male1 |
| Bengali | Female1 | Male1, Male2 |
| Tamil, Malayalam, Marathi | Female1 | Male1 |

For translated speech, choose a name supported in both languages.
Streaming TTS also accepts `--style`. Styles such as `Happy`, `News` or
`Conversational` require a voice with that style. Changing the option does
not give every voice that ability. If rejected, start again with `Neutral`.

## Setup checks

Run from the repository root with the virtual environment active. Install
only what you need. Each row is independent.

| Task | Python packages | Also needed |
| --- | --- | --- |
| Translation, transliteration, OCR, MP3 synthesis, direct ASR | `python -m pip install requests` | No external audio tools |
| [Compressed or concurrent ASR](python/stt/README.md#compress-recordings-before-upload) | `python -m pip install -r python/stt/requirements.txt` | FFmpeg with libopus |
| [Streaming TTS](python/tts/README.md#receive-audio-as-it-is-generated) | `python -m pip install websockets` | No microphone |
| [Python microphone](python/stt/README.md#transcribe-your-microphone) | `python -m pip install websockets pyaudio` | Microphone and PortAudio |
| [Browser dictation](web-app/README.md#run-locally) | None | Local HTTP server and microphone |
| [Offline regression tests](tests/README.md) | None | Python 3.8+ for Python tests; Node.js 22.7+ for browser tests |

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
