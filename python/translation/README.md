# Translate text and documents

[Set up Python and your API key](../../README.md#get-started) once. Run the
commands from the repository root. Only `requests` is needed. Each command
uses the live service and can consume translation credits.

## Translate a sentence

Start with the [English-to-Hindi Chandrayaan-3 example](../README.md#translate-a-sentence).
To try a different language pair, translate a Hindi word into Kannada:

```sh
python python/translation/translate.py --text "पानी" --source Hindi --target Kannada
```

Expect **ನೀರು**, the Kannada word for water. Want the same *sound* rather
than the same meaning? Try [transliteration](../transliteration/README.md).

[translate.py](translate.py) posts `inputText`, `inputLanguage` and
`outputLanguage` as JSON to `/v1/translate` and prints the plain-text result.
Use [language names](../../REFERENCE.md), not codes. If you don't know the
source, use `--source Auto` with a full sentence. Choose an explicit target.

## Translate several texts at once

Repeat `--text` for each label. This sends a single request.

```sh
python python/translation/translate_batch.py --source English --target Hindi --text "Water" --text "Milk"
```

Example output:

```text
1. पानी
2. दूध
```

[translate_batch.py](translate_batch.py) sends an array to `/v1/translate/batch`
and reads `translatedSentences` in input order. If an item is empty, the
script preserves the numbering, reports the missing position and exits with
an error. Retry only the missing items.

## Translate a document

Try the [library notice](../../samples/documents/notice.docx). Use a new
output filename. **Pick one** of these alternatives to avoid translating the
same notice three times:

```sh
python python/translation/translate_document.py samples/documents/notice.docx --source English --target Hindi --output notice-hi.docx
```

```sh
python python/translation/translate_document.py samples/documents/notice.html --source English --target Hindi --output notice-hi.html
```

```sh
python python/translation/translate_document.py samples/documents/notice.pdf --source English --target Hindi --output notice-hi.pdf
```

Open the output and look for the library notice in Hindi. The input stays
unchanged. PDFs are rebuilt from text; layout may change. For a scanned
page with no selectable text, [run OCR](../ocr/README.md) first, then
translate the recognized text or the searchable PDF.

[translate_document.py](translate_document.py) uploads `file`, `inputLanguage`
and `outputLanguage` as multipart form fields to `/v1/translate/document`.
Use matching input and output formats: HTML, DOC, DOCX or text-based PDF.
Batch and document translation also support `--source Auto`.
