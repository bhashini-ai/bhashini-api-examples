# Java examples

[Clone the repository and set your key](../README.md#get-started).
Run from the repository root. Each API command can use credits.
Use JDK 17+ and Maven. Compile once and copy the JSON dependency (Gson):

```sh
mvn -f java/pom.xml compile dependency:copy-dependencies
```

On Windows replace `classes:java` with `classes;java` in the quoted classpath.

## REST

```sh
java -cp "java/target/classes:java/target/dependency/*" Example translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
Replace `translate` with
`batch`, `transliterate`, `document`, `asr`, `ocr`, `pdf`, `tts` or `translate-speak`.
See [inputs and outputs](../REFERENCE.md#backend-commands) before running.

## WebSocket

Hear Kannada by playing the WAV chunks in `chunks/` in numeric order:

```sh
java -cp "java/target/classes:java/target/dependency/*" Example stream-tts samples/requests/tts.json WAV
```

Or send the Telugu recording at playback speed and see both interim and
final transcripts with English translation. Omit `English` for transcription only.

```sh
java -cp "java/target/classes:java/target/dependency/*" Example stream-stt samples/audio/telugu.wav Telugu English
```

Press Ctrl+C to stop. Check partial files and usage before retrying. Move
the existing `chunks/` directory before a new synthesis request.

[Example.java](src/main/java/Example.java) uses the JDK HTTP client. [SpeechStream.java](src/main/java/SpeechStream.java) receives WebSocket messages while sending audio.
