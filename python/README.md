# Python examples

[Get the repository and set your API key](../README.md#get-started) first.
Use Python 3.11 or newer and run commands from the repository root.
Only install the packages for the tasks you want to try.

## Set up Python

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

## Translate a sentence

This sends a live request and can use credits.

```sh
python python/translation/translate.py --text "Chandrayaan-3 is the third mission in the Chandrayaan programme, a series of lunar-exploration missions developed by ISRO." --source English --target Hindi
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
Now try [batch and document
translation](translation/README.md), [transliteration](transliteration/README.md),
[OCR and searchable PDFs](ocr/README.md), [speech synthesis](tts/README.md)
or [transcription](stt/README.md). For streaming without a microphone, start
with [a WAV file](stt/README.md#stream-a-recording).

When you return, activate the environment again with `source .venv/bin/activate`
or `.\.venv\Scripts\Activate.ps1` in PowerShell, then [set the key](../README.md#3-set-the-key-for-this-terminal).
Run `deactivate` to leave the environment.
