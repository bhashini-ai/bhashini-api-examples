# C# with .NET examples

[Clone the repository and set your key](../README.md#get-started).
Run from the repository root. Each API command can use credits.
Use the .NET 10 SDK. No additional packages are needed.

```sh
dotnet build dotnet
```

## REST

```sh
dotnet run --project dotnet --no-build -- translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
Replace `translate` with
`batch`, `transliterate`, `document`, `asr`, `ocr`, `pdf`, `tts` or `translate-speak`.
See [inputs and outputs](../REFERENCE.md#backend-commands) before running.

## WebSocket

Hear Kannada by playing the WAV chunks in `chunks/` in numeric order:

```sh
dotnet run --project dotnet --no-build -- stream-tts samples/requests/tts.json WAV
```

Or send the Telugu recording at playback speed and see both interim and
final transcripts with English translation. Omit `English` for transcription only.

```sh
dotnet run --project dotnet --no-build -- stream-stt samples/audio/telugu.wav Telugu English
```

Press Ctrl+C to stop. Check partial files and usage before retrying. Move
the existing `chunks/` directory before a new synthesis request.

[Program.cs](Program.cs) uses HttpClient. [SpeechStream.cs](SpeechStream.cs) uses ClientWebSocket.
