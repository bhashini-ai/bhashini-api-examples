import assert from "node:assert/strict";
import test from "node:test";
import { StreamingSpeechClient } from "../web-app/streaming-speech-client.js";

const selector = "Aa_-" + "1".repeat(18);
const secret = "Zz-_" + "2".repeat(39);
const current = `bha_v1_${selector}.${secret}`;
const legacy = "Ab9z".repeat(8);

function replaceGlobal(t, name, value) {
  const previous = Object.getOwnPropertyDescriptor(globalThis, name);
  Object.defineProperty(globalThis, name, { configurable: true, value });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, name, previous);
    else delete globalThis[name];
  });
}

test("both key formats reach the WebSocket unchanged with exactly one prefix", async (t) => {
  const sockets = [];
  class AudioWorkletNode {
    port = {};
    connect() {}
  }
  class AudioContext {
    audioWorklet = { addModule() {} };
    createMediaStreamSource() { return { connect() {} }; }
    createGain() { return { gain: {}, connect() {} }; }
  }
  replaceGlobal(t, "window", { AudioContext, AudioWorkletNode });
  replaceGlobal(t, "AudioWorkletNode", AudioWorkletNode);
  replaceGlobal(t, "navigator", { mediaDevices: { getUserMedia: async () => ({}) } });
  replaceGlobal(t, "WebSocket", class {
    constructor(url, protocols) { sockets.push({ url, protocols }); }
  });

  for (const key of [current, legacy]) {
    const client = new StreamingSpeechClient({ language: "Hindi", apiKey: " " + key + " " });
    const starting = client.start();
    client.updateConfig({ apiKey: "changed while waiting for microphone access" });
    await starting;
    assert.deepEqual(sockets.pop(), {
      url: "wss://tts.bhashini.ai/stt/stream",
      protocols: [`apikey.${key}`],
    });
  }
});

test("reject malformed keys before requesting microphone access without echoing the key", async (t) => {
  let requests = 0;
  replaceGlobal(t, "window", { AudioContext: class {}, AudioWorkletNode: class {} });
  replaceGlobal(t, "navigator", { mediaDevices: { getUserMedia() { requests++; } } });
  const client = new StreamingSpeechClient({ language: "Hindi", apiKey: legacy });
  for (const key of [
    "", " ", legacy.slice(1), legacy + "a", legacy.replace("A", "-"),
    "https://tts.bhashini.ai", "apikey." + current, current.replace("v1", "v2"),
    current.replace(".", "/"), current.replace(".", "x"), current.replace("_-", "_ "),
    current.replace(selector, selector.slice(1)), current.replace(selector, selector + "a"),
    current.slice(0, -1), current + "a", current + ".more",
  ]) {
    client.updateConfig({ apiKey: key });
    await assert.rejects(client.start(), (error) => {
      assert.match(error.message, /API key/);
      assert.ok(!error.message.includes(secret));
      return true;
    });
  }
  assert.equal(requests, 0);
});
