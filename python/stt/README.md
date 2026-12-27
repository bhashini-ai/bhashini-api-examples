# Turn speech into text

[Set up Python and your API key](../../README.md#get-started). Run from
the repository root. Transcription uses credits based on audio duration.
For live speech, skip to [microphone streaming](#transcribe-your-microphone).

## Transcribe a recording

Start with the [Kannada recording](../../samples/audio/kannada.wav).
Direct upload needs only `requests`, not FFmpeg or a microphone.

```sh
python python/stt/ASRClient.py samples/audio/kannada.wav --language Kannada --direct
```

Look for `Transcription:` and the recognized Kannada words in the `text` field.
Direct upload sends the [original recording](../../samples/README.md#recordings)
without changing its sample rate.
[ASRClient.py](ASRClient.py) sends `file` and `language` as multipart
fields to `/v1/asr`. Replace the path and spoken language for your own
WAV or MP3. Quote paths containing spaces.

### Transcribe your Hindi MP3

If you ran [Save one MP3](../tts/README.md#save-one-mp3) with the default
Hindi text, compare its transcript with the original paragraph:

```sh
python python/stt/ASRClient.py tts_output.mp3 --language Hindi --direct
```

For the [spoken English translation](../tts/README.md#translate-and-speak-in-one-request),
use `moon-en.mp3` and `--language English` instead.

## Compress recordings before upload

This optional path converts recordings to 16 kHz mono and encodes them as Ogg
Opus locally. Install [FFmpeg](https://ffmpeg.org/download.html) with
`libopus` support and put it on your PATH. Install the Python dependencies once:

```sh
ffmpeg -version
python -m pip install -r python/stt/requirements.txt
```

### One file

Without `--direct` the client compresses the recording. With no arguments
it uses the included Kannada sample.

```sh
python python/stt/ASRClient.py
```

### Several files at once

[ASRClientAsync.py](ASRClientAsync.py) makes **three live requests** for
the bundled Telugu, Hindi and Kannada recordings. Results are numbered
in that order even if a later request finishes first.

```sh
python python/stt/ASRClientAsync.py
```

For your own selection, repeat `--recording LANGUAGE FILE`. For example:

```sh
python python/stt/ASRClientAsync.py --recording Hindi samples/audio/hindi.wav --recording Telugu samples/audio/telugu.wav
```

If a request fails, check the numbered results before retrying. Do not
resubmit successful recordings. See [setup checks](../../REFERENCE.md#setup-checks)
if a package or encoder is missing.

## Stream a recording

Want to see live text without a microphone? [stream_file.py](stream_file.py)
plays the included Telugu recording into the WebSocket at its original speed.
Install only the streaming package and run:

```sh
python -m pip install websockets
python python/stt/stream_file.py
```

Look for `Interim:` updates followed by `Final:`. To also translate into
English, run this **instead**. Both operations use credits.

```sh
python python/stt/stream_file.py samples/audio/telugu.wav --language Telugu --translate-to English
```

Use a mono PCM16 WAV at 16 kHz, up to 30 seconds. The client sends raw
samples, not the WAV header, then requests a final result with `stop`.
Use [direct upload](#transcribe-a-recording) for the 48 kHz Kannada and
Hindi files. Press Ctrl+C to disconnect. Check usage before retrying.

## Transcribe your microphone

Install these packages once. PyAudio may require PortAudio. No FFmpeg
is needed. For dictation without PyAudio, use the [browser demo](../../web-app/README.md).

```sh
python -m pip install websockets pyaudio
```

```sh
python python/stt/MicrophoneStreamingClient.py
```

Speak a Kannada sentence and pause. Look for `transcript` and `isFinal`
in the messages. Add `--language Hindi` for Hindi. Press **Ctrl+C** to stop.

## Translate as you speak

After [microphone setup](#transcribe-your-microphone), add `--translate-to`.
Translation can use credits in addition to transcription.

```sh
python python/stt/MicrophoneStreamingClient.py --language Kannada --translate-to English
```

Say **ನಮಸ್ಕಾರ** and pause. Example output:

```text
Kannada: ನಮಸ್ಕಾರ  |  English: Hello
```

[MicrophoneStreamingClient.py](MicrophoneStreamingClient.py) sends a `start`
message with `translateToLanguage` to `wss://tts.bhashini.ai/stt/stream` and
streams 16 kHz mono PCM16 audio. Interim text changes as you speak.
The same connection returns `transcript` and `translatedTranscript`.
When `isFinal` is true the line is complete. Redirected output skips interim
guesses. This displays text, not speech. Pause before pressing **Ctrl+C**.
