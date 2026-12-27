# Node.js examples

[Clone the repository and set your key](../README.md#get-started).
Run from the repository root. Each API command can use credits.
Use Node.js 22.7 or newer. No npm install is needed.

## REST

```sh
node nodejs/example.mjs translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
Replace `translate` with
`batch`, `transliterate`, `document`, `asr`, `ocr`, `pdf`, `tts` or `translate-speak`.
See [inputs and outputs](../REFERENCE.md#backend-commands) before running.

## WebSocket

Hear Kannada by playing the WAV chunks in `chunks/` in numeric order:

```sh
node nodejs/example.mjs stream-tts samples/requests/tts.json WAV
```

Or send the Telugu recording at playback speed and see both interim and
final transcripts with English translation. Omit `English` for transcription only.

```sh
node nodejs/example.mjs stream-stt samples/audio/telugu.wav Telugu English
```

Press Ctrl+C to stop. Check partial files and usage before retrying. Move
the existing `chunks/` directory before a new synthesis request.

[example.mjs](example.mjs) uses fetch and FormData. [stream.mjs](stream.mjs) uses the native WebSocket client.
