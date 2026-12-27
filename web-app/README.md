# Bhashini.ai Streaming Speech Web Demo

This example shows how to use Bhashini AI's streaming speech-to-text WebSocket API from plain HTML and JavaScript.

## Files

- `index.html`: runnable demo UI
- `styles.css`: simple styling for the demo
- `streaming-speech-client.js`: framework-agnostic microphone streaming client
- `streaming-speech-demo.js`: small page wiring for the demo UI
- `pcm-capture.worklet.js`: AudioWorklet that emits microphone PCM chunks

## Run locally

Serve this directory over HTTP so microphone access and AudioWorklet loading work correctly.

From the repository root:

```bash
cd web-app
python3 -m http.server 8080 --bind 127.0.0.1
```

1. Open [the local demo](http://127.0.0.1:8080).
2. Paste the full key from [API Keys](https://app.bhashini.ai/my-api). Both new `bha_v1_` keys and existing 32-character keys work. Keep the dot in a new key. Do not paste the masked identifier, a URL or the `apikey.` prefix.
3. Select your spoken language, click **Start voice input** and allow microphone access. Speak a sentence, pause and click **Stop**.

The demo checks the format before requesting microphone access. The service
verifies the key when you connect. Live transcription can use credits.
Never embed a private key in a published web app.

## Reuse in your own web app

You can copy `streaming-speech-client.js` and `pcm-capture.worklet.js` into any web application.
The client does not depend on any framework.

Typical usage:

```js
import { StreamingSpeechClient } from "./streaming-speech-client.js";

const client = new StreamingSpeechClient({
  apiKey: "YOUR_API_KEY",
  language: "English",
  workletUrl: "./pcm-capture.worklet.js",
  onInterimTranscript: (text) => console.log("interim", text),
  onFinalTranscript: (text) => console.log("final", text),
  onStatusChange: (status) => console.log("status", status),
  onError: (error) => console.error(error),
});

await client.start();
// ...
await client.stop();
```

## Run the offline tests

From the repository root, use Node.js 22.7 or newer. No npm install, real key,
microphone or network connection is needed.

```bash
node --test tests/streaming-speech-client.test.mjs
```
