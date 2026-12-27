# PHP REST examples

Use the PHP 8.2+ command-line client with the cURL extension. You don't
need Composer or a web server. [Clone the repository and set your key](../README.md#get-started).
Run from the repository root. Each API request can use credits.

## Translate a sentence

Check the extension first. If PHP reports that cURL is missing, enable
it for the CLI interpreter shown by `php --ini`.

```sh
php --ri curl
```

```sh
php php/example.php translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
For your own
text, edit a local copy of [translate.json](../samples/requests/translate.json)
and pass its path after `translate`.

## Try another task

Replace `translate` with `batch`, `document`, `transliterate`, `tts`,
`translate-speak`, `asr`, `ocr` or `pdf`. Each has a ready-to-use input.
See [inputs and outputs](../REFERENCE.md#backend-commands) before running.
For example, choose one:

```sh
php php/example.php tts samples/requests/tts.json
```

Play `tts.mp3` to hear the [Kannada sentence about the Moon](../REFERENCE.md#hear-the-sentence-in-kannada-or-english).
To compare voices or models,
move the MP3 first and change the [speech settings](../REFERENCE.md#choose-a-speech-model)
in your own request file.

```sh
php php/example.php asr samples/audio/kannada.wav Kannada
```

This uploads the recording and prints the transcript. For live updates
instead, use a [WebSocket client](../go/README.md#websocket).

[example.php](example.php) shows how to send JSON, multipart files and raw
OCR XML using cURL. It reads the key from the environment. If the request
is interrupted, check usage before retrying.
