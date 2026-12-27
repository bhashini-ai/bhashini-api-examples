# Speech synthesis

POST /v1/synthesize for one MP3. For [streaming](websocket.md), put the same
object under ttsInput. The /v1 path is not a speech model selection.

```json
{
  "text": "ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು.",
  "language": "Kannada",
  "translateToLanguage": "English",
  "voiceName": "en-kn-f1",
  "ttsModelType": "TTS v2",
  "voiceStyle": "Neutral",
  "speechRate": 1
}
```

This speaks the English translation. To speak Kannada directly, omit
translateToLanguage and choose a Kannada voice such as kn-f1. Both translation
and synthesis are metered when combined.

Look up [voices.json](../contracts/voices.json) before choosing a voice.

- For TTS v1 choose a name in v1.byLanguage such as Female1, use Neutral
  and omit ttsModelType. For translation check both source and target lists.
- For TTS v2 or TTS v3 use catalog.voices and set ttsModelType explicitly.
  If omitted, a recognized catalog voice currently selects TTS v2.
  Prefer a voice native to the spoken language. Native language describes
  the speaker, not a hard backend language restriction.
- Style defaults to Neutral. Check the individual list: hi-m3 needs
  Conversational. Public listings are not a live model readiness check.
- Use speechRate 1 for normal speed. Check returned audio before saving
  it; don't decode MP3 bytes as JSON.
