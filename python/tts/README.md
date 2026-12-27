# Turn text into speech

[Set up Python and your API key](../../README.md#get-started). Run these
commands from the repository root. Each live request can use credits.
Choose REST for one MP3 or [WebSocket](#receive-audio-as-it-is-generated)
for audio chunks.

## Save one MP3

```sh
python python/tts/simple_tts.py
```

Look for **Audio written to tts_output.mp3**. Play the file to hear a Hindi
paragraph about the solar system. To check it, [transcribe this Hindi MP3](../stt/README.md#transcribe-your-hindi-mp3).

To speak your own text, supply the language and voice as well. **Each run
replaces `tts_output.mp3`** in the current directory.

```sh
python python/tts/simple_tts.py --text "We saw the Moon through a telescope." --language English --voice Female1
```

[simple_tts.py](simple_tts.py) sends `text`, `language` and `voiceName` as
JSON to `/v1/synthesize`. The response is audio, not JSON. For a rejected
voice, check the [voice IDs and supported styles](../../REFERENCE.md#voices-and-styles).

## Choose TTS v2 or v3

Use `--model` to choose **how speech is generated** and `--voice` to choose
**who speaks**. All three examples on this page accept `--model v2` or
`--model v3` with the same [catalog of voices and styles](../../REFERENCE.md#tts-v2-and-v3-voices).

Listen to `kn-f1` read the same sentence in Kannada using TTS v2:

```sh
python python/tts/simple_tts.py --text "ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು." --language Kannada --voice kn-f1 --model v2
```

To compare, rename `tts_output.mp3` first, then run the same command with
`--model v3`. Each run is a separate synthesis request. You can also
specify `--style News` for this voice. The default style is `Neutral`.

**What if I omit `--model`?** The examples leave the choice to the API.
It currently selects TTS v2 for catalog IDs such as `kn-f1` and TTS v1
for language-specific names such as `Male1` and `Female1`. Those v1 names
cannot be used with `--model v2` or `--model v3`.

## Translate and speak in one request

To hear the Kannada sentence in English, choose an English voice and a new
output filename. Here `--model v3` selects the model that speaks the translation.
**Translation and synthesis are metered separately.**

```sh
python python/tts/translate_and_synthesize.py --text "ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು." --source Kannada --target English --voice en-kn-f1 --model v3 --output moon-en.mp3
```

Play `moon-en.mp3`. You should hear something like “We saw the Moon through a telescope.”
[translate_and_synthesize.py](translate_and_synthesize.py) adds
`translateToLanguage` to the same request. To see the translated words
instead of hearing them, use [text translation](../translation/README.md).

## Receive audio as it is generated

Install the streaming package once:

```sh
python -m pip install websockets
```

Move any previous `chunk_*` files first. Numbering restarts at zero and
matching filenames are overwritten. Pick one example:

```sh
python python/tts/websocket_tts.py --text "हमने दूरबीन से चाँद देखा।" --lang Hindi --voice Male1
```

Or try slower English speech in WAV files using TTS v3:

```sh
python python/tts/websocket_tts.py --text "We saw the Moon through a telescope." --lang English --voice en-kn-f1 --model v3 --encoding WAV --speech-rate 0.85
```

[websocket_tts.py](websocket_tts.py) sends `Synthesize` to
`wss://tts.bhashini.ai/stream/tts` and saves each binary message. Wait for
**Synthesis complete**, then play the chunks in numeric order. The script
does not play them automatically.

| Encoding | First file | Use |
| --- | --- | --- |
| `MP3` (default) | `chunk_0.mp3` | Compact audio for listening |
| `WAV` | `chunk_0.wav` | Audio editors and players |
| `LINEAR16` | `chunk_0.pcm` | Raw 16-bit samples for software that knows the voice's sample rate |

The default `--style` is `Neutral`. Check the [TTS v2 and v3 voices](../../REFERENCE.md#tts-v2-and-v3-voices)
before changing voices: `hi-m3`, for example, requires `--style Conversational`.
A speech rate of `1.0` is normal;
`1.25` is faster. Press **Ctrl+C** to request cancellation. The client
sends `Stop` if connected. Interrupted runs can leave partial output.
Check saved files and usage before retrying.
