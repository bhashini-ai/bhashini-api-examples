# Sample inputs

These files require no downloads beyond the checkout.
**Running the examples against the API
can still use credits.** Run commands from the repository root.

## Request bodies

The [JSON files](requests/) are ready-to-send REST bodies for Node.js,
Java, .NET, PHP, Go and cURL. [See which command uses each one](../REFERENCE.md#backend-commands).
For streaming synthesis the client wraps the same JSON in a WebSocket event.
Keep credentials out of these files.

## Recordings

All three [transcription samples](../python/stt/README.md) are mono, 16-bit
PCM WAV files. The table shows the original sample rates and playback
durations, not the rounded seconds used for billing.

| Recording | Sample rate | Duration |
| --- | ---: | ---: |
| [Kannada](audio/kannada.wav) | 48 kHz | 8.97 s |
| [Hindi](audio/hindi.wav) | 48 kHz | 8.39 s |
| [Telugu](audio/telugu.wav) | 16 kHz | 23.06 s |

Use Telugu for [file streaming](../python/stt/README.md#stream-a-recording)
and any of the three for REST transcription.

## Library notice

> Library notice
>
> The library is open on Saturday.
>
> Bring your library card to borrow books.

- [HTML](documents/notice.html), [Word](documents/notice.docx) and
  [selectable PDF](documents/notice.pdf) contain the same English text for
  [document translation](../python/translation/README.md#translate-a-document).
- [JPEG](images/notice.jpg) is an image of that page for [OCR](../python/ocr/README.md).
- [Example OCR XML](documents/scan.xml) contains synthetic word positions
  for that image, not a saved production response. Use it to
  [make a searchable PDF](../python/ocr/README.md#create-a-searchable-pdf)
  without first running OCR.
