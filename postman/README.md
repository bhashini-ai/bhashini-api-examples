# Explore REST with Postman

1. [Create an API key](../README.md#1-get-an-api-key). Import [Bhashini.postman_collection.json](Bhashini.postman_collection.json) into Postman.
2. In a private environment, create a secret variable named `BHASHINI_API_KEY`. Set its **local** value to the full key and select that environment. Do not share or export its value. Postman does not read your shell variable automatically.
3. Open **translate** and send just that request. Expect HTTP 200 and a [Hindi translation of the Chandrayaan-3 sentence](../README.md#4-translate-a-sentence). **Do not run the whole collection** unless you intend to use credits for every request.

## Try another request

- **batch** translates two English sentences into Hindi in one request. Look for both results in `translatedSentences`, in input order.
- **transliterate** writes the second Hindi sentence in Kannada script. [Compare the results](../REFERENCE.md#translation-or-transliteration). You can send either request independently.
- **tts** reads a sentence about the Moon in Kannada. **translate-speak** translates [the same sentence](../REFERENCE.md#hear-the-sentence-in-kannada-or-english) into English and reads it aloud. Save either response as an MP3. To change the speaker, choose [a voice and model](../REFERENCE.md#voices-and-styles) for the language you want to hear.
- For uploads, use the local [samples](../samples/README.md). If Postman cannot resolve the relative file paths, select each file manually in the request body. Do not upload private recordings to a shared workspace.

| Request | Body | Save or view |
| --- | --- | --- |
| document | Form-data file: `samples/documents/notice.html` | Translated HTML |
| asr | Form-data file: `samples/audio/telugu.wav` | Transcript JSON |
| ocr | Form-data file: `samples/images/notice.jpg` | OCR XML |
| pdf | Binary file: `samples/documents/scan.xml` or a saved OCR response | Searchable PDF |

Authentication is inherited from the collection. Do not put your key in a URL.
For WebSocket examples, choose a [backend client](../README.md#choose-a-task).
