# Write the same sounds in another script

[Set up Python and your API key](../../README.md#get-started), then run
this from the repository root. Only `requests` is needed. The live request
can use credits.

```sh
python python/transliteration/transliterate.py --text "हमने दूरबीन से चाँद देखा।" --source Devanagari --target Kannada
```

The result is still Hindi, written in Kannada script: **ಹಮನೇ ದೂರಬೀನ ಸೇ ಚಾಁದ ದೇಖಾ।**
For comparison, [translating the same sentence](../translation/README.md#translate-a-sentence)
into Kannada gives a sentence such as **ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು.**

Use **script names**, not languages. For this Hindi sentence, the source
is `Devanagari`, not `Hindi`. See the [quick reference](../../REFERENCE.md).
If the request fails, check both names and the direction of conversion.

[transliterate.py](transliterate.py) posts a JSON object containing
`inputText`, `inputScript` and `outputScript` to `/v1/transliterate` and
prints the plain-text response.
