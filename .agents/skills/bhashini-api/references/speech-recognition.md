# Speech recognition

For one complete transcript POST /v1/asr with multipart file and language.
Read the JSON text field. Use an explicit language when known; Auto can fail
on short or ambiguous audio.

Do not send model or transcription mode fields in uploads or stream start
messages. For a different writing system, use transliteration.

For live Kannada captions with English translation, start a
[recognition stream](websocket.md):

```json
{
  "event": "start",
  "language": "Kannada",
  "translateToLanguage": "English",
  "useVad": true,
  "inputEncoding": {
    "encoding": "linear16", "samplingRate": 16000, "numChannels": 1,
    "bitsPerSample": 16, "isSigned": true, "isBigEndian": false
  }
}
```

Send signed, little-endian mono PCM16 bytes at 16 kHz. Decode and resample
first; no WAV header or base64. For one short recording set useVad to false.
Replace provisional transcript text until isFinal is true, then commit it once.
Read translatedTranscript separately. Omit translateToLanguage for transcription
alone. For script conversion the streaming field is transliterateToLanguage
(a language), not REST outputScript. Speech events are not transcripts.
