# REST with cURL

For one translation without a checkout, use the [quick start](../README.md#try-curl-instead).
For file uploads and other examples, [clone the repository and set your key](../README.md#get-started).
Run from the repository root using Bash and cURL 7.55+.

```sh
bash curl/run.sh translate
```

Expect a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence).
To try another request,
replace `translate` with one of the following names. **Each run can use credits.**

| Task | Result |
| --- | --- |
| `batch` | JSON with two Hindi sentences in the same order as the English inputs |
| `transliterate` | A Hindi sentence written in Kannada script |
| `asr` | Transcript JSON in the terminal |
| `tts` | A Kannada sentence about the Moon in `tts.mp3` |
| `translate-speak` | The [same sentence in English](../REFERENCE.md#hear-the-sentence-in-kannada-or-english) in `translate-speak.mp3` |
| `document` | `translated.html` |
| `ocr` | `notice.xml` |
| `pdf` | `searchable.pdf` from the sample XML, not the output of `ocr` |

Compare the [translation and transliteration results](../REFERENCE.md#translation-or-transliteration).
[run.sh](run.sh) shows how to send JSON, multipart files and raw XML.
It uses fixed [sample inputs](../samples/README.md) and refuses to overwrite files.
Move previous output before repeating a request. Keep the API key out of URLs,
shell tracing and command arguments. Use a [backend client](../README.md#choose-a-task)
for WebSockets.
