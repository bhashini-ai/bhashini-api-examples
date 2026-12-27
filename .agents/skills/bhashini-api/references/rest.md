# REST quick reference

POST to `https://tts.bhashini.ai` plus the exact path. Read
[OpenAPI](../contracts/openapi.json) for required fields and examples.
Use UTF-8 JSON for structured bodies. Let the HTTP library build multipart
boundaries and include a filename. Don't send a local path in place of file bytes.

| Path | Input | Success |
| --- | --- | --- |
| /v1/translate | JSON object | Plain text |
| /v1/translate/batch | JSON array, not a wrapper object | JSON with translatedSentences |
| /v1/translate/document | Multipart file, inputLanguage, outputLanguage | Translated document bytes |
| /v1/transliterate | JSON object | Plain text |
| /v1/normalize | JSON object | Plain text |
| /v1/synthesize | JSON object | MP3 bytes, audio/mpeg |
| /v1/asr | Multipart file and language | JSON with text |
| /v1/ocr | Multipart file | XML |
| /v1/ocr/text-pdf | Raw OCR XML, application/xml | PDF bytes |

Treat remote filenames and markup as untrusted. Don't render returned HTML
directly or pass a remote filename into a filesystem path without validation.
