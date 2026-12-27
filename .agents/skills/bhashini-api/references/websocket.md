# Streaming protocol

Connect with the [API key subprotocol](authentication.md). See
[AsyncAPI](../contracts/asyncapi.json) for the client message shapes.
Use a bounded send queue, a concurrent receiver and an explicit terminal state.
Reassemble fragmented WebSocket messages before decoding JSON or audio.
Don't confuse frame boundaries with message boundaries.

## Generate speech

Open `wss://tts.bhashini.ai/stream/tts?encoding=MP3`. Choose MP3, WAV or
LINEAR16. Send a text message:

```json
{"event":"Synthesize","ttsInput":{"text":"ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು.","language":"Kannada","voiceName":"kn-f1","ttsModelType":"TTS v3"}}
```

Process binary messages in order. Don't concatenate WAV headers or assume
raw audio has the ASR input rate. Finish on text event `done`. An `error`
event is terminal even if another message follows. To cancel, send
`{"event":"Stop"}` if connected and close. Keep already received chunks.

## Recognize speech

Open `wss://tts.bhashini.ai/stt/stream`. Send the
[start message](speech-recognition.md), then binary PCM. For continuous
capture, `{"event":"finalize"}` flushes the current utterance. At end of input
send `{"event":"stop"}` and allow a bounded wait for pending final results.
Don't wait for a TTS-style done event. Handle an error field, language detection
failure, inactivity timeout and early close. Stop the microphone and release
the socket on every exit path.
