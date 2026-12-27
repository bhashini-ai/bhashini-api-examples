# Bhashini.ai API examples

Bhashini.ai’s REST and WebSocket APIs enable developers to build multilingual
applications for Indian languages and English.

Use the **REST** examples to translate text and documents, transliterate
between scripts, extract text from scanned pages, transcribe recordings
or synthesize speech. Use the **WebSocket** examples to receive live
transcripts and translations or stream synthesized audio as it is generated.

| Choose your starting point | What you'll need |
| --- | --- |
| [Python](python/README.md) | Python 3 and a virtual environment |
| [Node.js / JavaScript](nodejs/README.md) | Node.js 22.7+ |
| [Java](java/README.md) | JDK 17+ and Maven |
| [C# / .NET](dotnet/README.md) | .NET 10 SDK |
| [PHP (REST only)](php/README.md) | PHP 8.2+ CLI with cURL |
| [Go](go/README.md) | Go 1.26+ |
| [cURL](#try-curl-instead) | A terminal, no checkout for your first translation |
| [Postman](postman/README.md) | Import the REST collection and set a local key |
| [Browser dictation](web-app/README.md) | Local web server and a microphone |

[Use Codex or another coding agent](#use-a-coding-agent) · [Choose a task](#choose-a-task) · [Troubleshooting](#troubleshooting)

## Use a coding agent

Start in **your application repository** and ask your coding agent to
integrate Bhashini.ai APIs using the [integration guide](.agents/skills/bhashini-api/SKILL.md).

You need a [Bhashini.ai API key](#1-get-an-api-key) to make live API calls.
Store it in the `BHASHINI_API_KEY` environment variable on your backend.
Never include your API key in prompts or source code.

For a one-off task, try this prompt:

```text
Follow https://github.com/bhashini-ai/bhashini-api-examples/blob/main/.agents/skills/bhashini-api/SKILL.md
Add live Kannada captions with English translation to my application.
Use the existing backend stack and BHASHINI_API_KEY. Keep the key off the client.
Test with a mock WebSocket, including interim results, cancellation and failures.
Do not call the live API or use customer recordings.
```

**For repeated use with Codex**, review the [skill folder](.agents/skills/bhashini-api/)
and ask Codex to install it:

```text
$skill-installer Install the bhashini-api skill from https://github.com/bhashini-ai/bhashini-api-examples/tree/main/.agents/skills/bhashini-api
```

Alternatively, copy that entire folder from a reviewed revision into
`.agents/skills/bhashini-api/` in your own repository for your team. Use
one installation method. Refresh the copy when adopting newer API contracts.
Then ask, for example:

```text
$bhashini-api Add TTS v3 Kannada speech synthesis to my backend.
Return an MP3 and add offline tests. Do not send a live request.
```

The skill includes [REST and WebSocket contracts, catalogs and a local validator](contracts/README.md).
Other agents can start with [llms.txt](llms.txt). When you're ready to make
a live request, follow the steps below.

## Get started

### 1. Get an API key

Sign in to [API Keys](https://app.bhashini.ai/my-api). With an active
[API-enabled plan](https://app.bhashini.ai/plans), enter a name, choose an
expiry and select **Create API key**. Save the **full key** somewhere private
before selecting **I have saved it**. You can't display it again.

The examples send data to the live service and can use credits. Start small.

### 2. Get the examples

Run these commands once. Skip this step for the [single cURL request](#try-curl-instead).
Postman users can go directly to the [collection guide](postman/README.md).

```sh
git clone https://github.com/bhashini-ai/bhashini-api-examples.git
cd bhashini-api-examples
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

### 4. Translate a sentence

Each guide uses the same English sentence for the first translation request:

> Chandrayaan-3 is the third mission in the Chandrayaan programme, a series of lunar-exploration missions developed by ISRO.

From the repository root, run the translation command in the guide for your language:
[Python](python/README.md), [Node.js](nodejs/README.md), [Java](java/README.md),
[C#](dotnet/README.md), [PHP](php/README.md) or [Go](go/README.md).

The API returns the Hindi translation as plain text. Example response:

> चंद्रयान-3 चंद्रयान कार्यक्रम में तीसरा मिशन है, जो इसरो द्वारा विकसित चंद्र-अन्वेषण मिशनों की एक श्रृंखला है।

A successful response confirms that your client can authenticate and reach
the translation API. Next, [compare translation and transliteration](REFERENCE.md#translation-or-transliteration)
or [choose another task](#choose-a-task).

### Try cURL instead

This is an alternative to step 4, not an extra check. It makes another live
request if you already ran another client. In Bash or zsh, after step 3:

```sh
printf 'X-API-KEY: %s\n' "$BHASHINI_API_KEY" | curl -fsS --max-time 60 --header @- \
  --header 'Content-Type: application/json' \
  --data '{"inputText":"Chandrayaan-3 is the third mission in the Chandrayaan programme, a series of lunar-exploration missions developed by ISRO.","inputLanguage":"English","outputLanguage":"Hindi"}' \
  https://tts.bhashini.ai/v1/translate
```

The response is plain text, not JSON. For more requests, see the [cURL guide](curl/README.md).

## Choose a task

Use **REST** for one complete result or **WebSocket** for live updates.
Node.js, Java, .NET and Go share the same commands. PHP supports the
same REST commands, but not `stream-tts` or `stream-stt`. Use the
[backend command reference](REFERENCE.md#backend-commands) for inputs and
outputs. [cURL](curl/README.md) and [Postman](postman/README.md) cover REST.

| I want to... | Backend command | Python or browser |
| --- | --- | --- |
| Translate a sentence or batch | `translate`, `batch` | [Text translation](python/translation/README.md) |
| Translate a document | `document` | [Document translation](python/translation/README.md#translate-a-document) |
| Write the same sounds in another script | `transliterate` | [Transliteration](python/transliteration/README.md) |
| Read printed text from a JPEG or PDF | `ocr` | [OCR](python/ocr/README.md) |
| Create a searchable PDF from OCR XML | `pdf` | [XML to PDF](python/ocr/README.md#create-a-searchable-pdf) |
| Hear a Kannada sentence as an MP3 | `tts` | [TTS and model selection](python/tts/README.md#choose-tts-v2-or-v3) |
| Hear the same sentence in English | `translate-speak` | [Translate and speak](python/tts/README.md#translate-and-speak-in-one-request) |
| Transcribe a recording | `asr` | [File upload](python/stt/README.md) |
| Receive audio as it is generated | `stream-tts` | [Streaming TTS](python/tts/README.md#receive-audio-as-it-is-generated) |
| Stream a recording with optional translation | `stream-stt` | [File streaming](python/stt/README.md#stream-a-recording) |
| Dictate live | Use a microphone demo | [Browser](web-app/README.md) or [Python](python/stt/README.md#transcribe-your-microphone) |

Try the [included samples](samples/README.md) before uploading your own files.
Only send material you have permission to use.

## Returning to the examples

Open a terminal in `bhashini-api-examples` and [set the key](#3-set-the-key-for-this-terminal).
Python users should also reactivate their [virtual environment](python/README.md).
No need to clone or reinstall. Close the terminal when finished or clear
the key with `unset BHASHINI_API_KEY` (PowerShell: `Remove-Item Env:BHASHINI_API_KEY`).

## Authentication and billing

Backend clients read `BHASHINI_API_KEY`. REST sends it in `X-API-KEY`. WebSocket
clients add `apikey.` as the subprotocol prefix. The local browser demo
takes the key directly in a password field, not from your shell. In production,
keep your key on your backend, not in a browser bundle or mobile app. Do not
log request headers or WebSocket subprotocols.

| Operation | Usage measured |
| --- | --- |
| Speech synthesis, translation and transliteration | Characters |
| Speech recognition | Audio duration in seconds (rounded up) |
| OCR | Pages |
| Translate and speak, or transcribe and translate | Both operations separately |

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

[Apache License 2.0](LICENSE)
