# Go REST and WebSocket examples

Use Go 1.26 or newer. [Clone the repository and set your key](../README.md#get-started).
Run from the repository root, not inside `go/`. Each API request can use credits.

## Build once

```sh
go -C go mod download
go -C go build -o bhashini .
```

This downloads the pinned WebSocket library and builds the client in `go/`.
On Windows, use `-o bhashini.exe` and run `.\go\bhashini.exe` instead of
`./go/bhashini`. Rebuild after changing Go code, not after editing a sample.

## REST

```sh
./go/bhashini translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
For your own
text, edit a local copy of [translate.json](../samples/requests/translate.json)
and pass its path after `translate`.

Replace `translate` with `batch`, `document`, `transliterate`, `tts`,
`translate-speak`, `asr`, `ocr` or `pdf` for other examples.
See [inputs and outputs](../REFERENCE.md#backend-commands) before running.

## WebSocket

To hear Kannada, stream speech using the [TTS v3 sample](../samples/requests/tts.json):

```sh
./go/bhashini stream-tts samples/requests/tts.json WAV
```

Play the WAV files in `chunks/` in numeric order. Move the directory before
running again. Use `MP3` (default) or `LINEAR16` for other encodings.
Change the [model, voice and style](../REFERENCE.md#choose-a-speech-model)
in a copy of the JSON, or use [translate-speak.json](../samples/requests/translate-speak.json)
for spoken English translation.

To see a live Telugu transcript with English translation, use the included
16 kHz recording. Omit `English` to transcribe without translation charges.

```sh
./go/bhashini stream-stt samples/audio/telugu.wav Telugu English
```

Interim lines are revisions of the same utterance. Wait for `Final:`.
Use a mono PCM16 WAV at 16 kHz, up to 30 seconds. Press Ctrl+C to stop.
Check partial output and usage before retrying.

[main.go](main.go) uses Go's HTTP client. [stream.go](stream.go) uses
`github.com/coder/websocket` for both streams.
