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
| `batch`, `asr` | JSON in the terminal |
| `transliterate` | Text in the terminal |
| `tts`, `translate-speak` | `tts.mp3` or `translate-speak.mp3` |
| `document` | `translated.html` |
| `ocr` | `notice.xml` |
| `pdf` | `searchable.pdf` from the sample XML, not the output of `ocr` |

[run.sh](run.sh) shows how to send JSON, multipart files and raw XML.
It uses fixed [sample inputs](../samples/README.md) and refuses to overwrite files.
Move previous output before repeating a request. Keep the API key out of URLs,
shell tracing and command arguments. Use a [backend client](../README.md#choose-a-task)
for WebSockets.
