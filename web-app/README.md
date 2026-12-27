# Dictate in your browser

Speak into your microphone and see text appear as you talk. This local
HTML and JavaScript demo streams speech to the Bhashini.ai WebSocket API.
**It uses live transcription credits.** You need a [full API key](../README.md#1-get-an-api-key)
but no Python client packages, shell key variable or Node.js build.

## Run locally

From the repository root, start a local server. Python only serves files
from `web-app`. The browser connects to the speech service directly.

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory web-app
```

On Windows use `py -3` instead of `python3`. Leave that terminal open.

1. Open [the local demo](http://127.0.0.1:8080). Don't double-click the HTML file.
2. Paste the full key in the password field. Both `bha_v1_` and existing 32-character keys work. Keep the dot in a new key. Omit the `apikey.` prefix.
3. Select the language you will speak, click **Start voice input** and allow microphone access.
4. Speak a short sentence and pause. Watch the temporary words settle into a final transcript.
5. Click **Stop**, close the tab and press **Ctrl+C** in the terminal to stop the local server.

The demo checks key format before asking for microphone permission.
Only the service can verify that the key works. If nothing appears, check
the displayed status, microphone permission and [setup checks](../REFERENCE.md#setup-checks).
For a translated transcript use the [Python microphone example](../python/stt/README.md#translate-as-you-speak).

## Reuse in your own web app

[The page](index.html) and [its event handlers](streaming-speech-demo.js)
show how to connect a password input, language selector and buttons to the
[streaming client](streaming-speech-client.js). Keep the [audio worklet](pcm-capture.worklet.js)
available at the configured URL. It captures microphone samples without
a framework.

For a **local** experiment, read the user's own key when they click Start.
This simplified module uses the element IDs from the demo. It illustrates
the handlers; don't add a second client to the running demo.

```js
import { StreamingSpeechClient } from "./streaming-speech-client.js";

const client = new StreamingSpeechClient({
  workletUrl: "./pcm-capture.worklet.js",
  onInterimTranscript: text => console.log("interim", text),
  onFinalTranscript: text => console.log("final", text),
  onError: error => console.error(error.message),
});

document.querySelector("#startButton").onclick = async () => {
  client.updateConfig({
    apiKey: document.querySelector("#apiKeyInput").value,
    language: document.querySelector("#languageSelect").value,
  });
  await client.start();
  document.querySelector("#stopButton").disabled = false;
};
document.querySelector("#stopButton").onclick = () => client.stop();
```

The client connects to `wss://tts.bhashini.ai/stt/stream` using the
`apikey.` subprotocol prefix, sends `start` and streams 16 kHz mono PCM16
audio. Replace interim text as it changes and commit only final results.

**Do not ship a shared key in a public browser app.** A password field
only hides typing. For a hosted service using your organization's key,
keep the key on your backend and authenticate users there. Avoid logging
credentials, audio or transcripts in production.

## Run the offline tests

From the repository root, use Node.js 22.7 or newer. No npm install, real key,
microphone or network connection is needed.

```sh
node --test tests/streaming-speech-client.test.mjs
```
