# Text and documents

Use language names and script names exactly as listed in
[languages.json](../contracts/languages.json), not locale codes. A recognized
name doesn't guarantee support for every pair.

Translate meaning with POST /v1/translate:

```json
{"inputText":"We saw the Moon through a telescope.","inputLanguage":"English","outputLanguage":"Hindi"}
```

Use Auto only on the source side of translation. For /v1/translate/batch
send a nonempty array of these objects. Check the length of translatedSentences
against the inputs. Keep indices aligned, even if an individual translation is
empty. Flag missing results rather than resubmitting successful items.

For HTML, DOC, DOCX or PDF use /v1/translate/document with a file and both
languages. Save by actual response media type. For a scan use OCR first.

To change script without translating, POST /v1/transliterate:

```json
{"inputText":"हमने दूरबीन से चाँद देखा।","inputScript":"Devanagari","outputScript":"Kannada"}
```

Prefer inputScript. The API also accepts inputLanguage to infer the script.
For number and abbreviation expansion use POST /v1/normalize:

```json
{"text":"The trip took 12 hours.","language":"English"}
```
