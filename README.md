# Bhashini.ai API examples

Translate a word, listen to a sentence, transcribe a recording or read a
scanned page. **Start by translating “Water” into Hindi.** You don't need
a microphone, a sample file or any audio software for your first request.

[Already set up?](#returning-to-the-examples) · [Choose a task](#choose-a-task) · [Troubleshooting](#troubleshooting)

## Get started

### 1. Get an API key

Sign in to [API Keys](https://app.bhashini.ai/my-api). With an active
[API-enabled plan](https://app.bhashini.ai/plans), enter a name, choose an
expiry and select **Create API key**. Save the **full key** somewhere private
before selecting **I have saved it**. You can't display it again.

The examples send data to the live service and can use credits. Start small.
Want to explore without a key? [Run the offline checks](#check-the-examples-offline).

### 2. Set up Python

Use Git and Python 3 (3.11 or newer recommended). Open a terminal where
you keep projects. For [cURL only](#try-curl-instead), skip installation
and go straight to the key prompt below.

```sh
git clone https://github.com/bhashini-ai/bhashini-api-examples.git
cd bhashini-api-examples
```

**macOS or Linux (Bash or zsh)**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

**Windows (PowerShell 7.1+)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install requests
```

### 3. Set the key for this terminal

Paste the full key when prompted, without an `apikey.` prefix. These prompts
keep the key out of shell history. Do not put it in source code or URLs.

**Bash or zsh** (press Enter after pasting the key):

```sh
export BHASHINI_API_KEY
printf 'Bhashini.ai API key: '
read -rs BHASHINI_API_KEY
```

**PowerShell 7.1+**:

```powershell
$env:BHASHINI_API_KEY = Read-Host "Bhashini.ai API key" -MaskInput
```

### 4. Translate your first word

Run Python commands from the repository root in the same terminal:

```sh
python python/translation/translate.py --text "Water" --source English --target Hindi
```

Expect a Hindi word such as **पानी**. If you see it, your Python setup,
credentials and connection worked. [Choose another task](#choose-a-task).

### Try cURL instead

This is an alternative to step 4, not an extra check. It makes another live
request if you already ran Python. In Bash or zsh, after step 3:

```sh
printf 'X-API-KEY: %s\n' "$BHASHINI_API_KEY" | curl -fsS --max-time 60 --header @- \
  --header 'Content-Type: application/json' \
  --data '{"inputText":"Water","inputLanguage":"English","outputLanguage":"Hindi"}' \
  https://tts.bhashini.ai/v1/translate
```

The response is plain text, not JSON. No repository checkout is needed.

## Choose a task

Use **REST** for one complete result or **WebSocket** for live updates.
The guides include commands, expected results and any extra packages needed.

| I want to... | Guide |
| --- | --- |
| Translate one sentence or a batch | [Text translation](python/translation/README.md) |
| Translate a Word, HTML or PDF file | [Document translation](python/translation/README.md#translate-a-document) |
| Write the same sounds in another script | [Transliteration](python/transliteration/README.md) |
| Read printed text in a JPEG or PDF | [Optical character recognition (OCR)](python/ocr/README.md) |
| Create a searchable PDF from saved OCR results | [XML to PDF](python/ocr/README.md#create-a-searchable-pdf) |
| Turn text into an MP3 | [Text to speech (TTS)](python/tts/README.md) |
| Type in Kannada and hear English | [Translate and speak](python/tts/README.md#translate-and-speak-in-one-request) |
| Transcribe one recording or several | [Speech to text (STT or ASR)](python/stt/README.md) |
| Receive audio as it is generated | [Streaming TTS](python/tts/README.md#receive-audio-as-it-is-generated) |
| Dictate into a browser | [Local browser demo](web-app/README.md#run-locally) |
| See live transcripts with optional translation | [Microphone streaming](python/stt/README.md#transcribe-your-microphone) |

Try the [included samples](samples/README.md) before uploading your own files.
Only send material you have permission to use.

## Returning to the examples

Open a terminal in `bhashini-api-examples`. Activate the existing environment
with `source .venv/bin/activate` (Bash/zsh) or `.\.venv\Scripts\Activate.ps1`
(PowerShell), then [set the key](#3-set-the-key-for-this-terminal). No need
to clone, reinstall packages or create another key. When finished, close
the terminal or clear the key with `unset BHASHINI_API_KEY` (PowerShell:
`Remove-Item Env:BHASHINI_API_KEY`) and run `deactivate`.

## Authentication and billing

Python reads `BHASHINI_API_KEY`. REST sends it in `X-API-KEY`. WebSocket
clients add `apikey.` as the subprotocol prefix. The local browser demo
takes the key directly in a password field, not from your shell.

| Operation | Usage measured |
| --- | --- |
| Speech synthesis, translation and transliteration | Characters |
| Speech recognition | Audio duration |
| OCR | Pages |
| Translate and speak, or transcribe and translate | Both operations separately |
| Searchable PDF from saved XML and standalone text normalization | Authentication required; currently no separate meter |

See [plans](https://app.bhashini.ai/plans), [Billing & usage](https://app.bhashini.ai/billing)
and the [REST API reference](https://tts.bhashini.ai/openapi/ui/).
For language names, script names, voices and styles, see the
[quick reference](REFERENCE.md).

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| Missing key or HTTP 401 | [Set the key](#3-set-the-key-for-this-terminal) again. Use the full unexpired key, not its masked identifier. |
| HTTP 400 | Check [language, script and voice names](REFERENCE.md) and the input file format. |
| Billing rejected | Check your active plan and available credits before submitting again. |
| Timeout or interrupted connection | Check saved output and usage before retrying. A timeout doesn't prove the request failed. |
| Missing module, file or microphone | See [setup checks](REFERENCE.md#setup-checks). |

## Check the examples offline

From the repository root, run `python3 -B -m unittest discover -s tests`
(Windows: `py -3 -B -m unittest discover -s tests`). Tests use synthetic keys
and mock the API and microphone. No paid requests or speech packages are
needed. See also [browser tests](web-app/README.md#run-the-offline-tests).

[Apache License 2.0](LICENSE)
