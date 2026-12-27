# Write the same sounds in another script

[Set up Python and your API key](../../README.md#get-started), then run
this from the repository root. Only `requests` is needed. The live request
can use credits.

```sh
python python/transliteration/transliterate.py --text "पानी" --source Devanagari --target Kannada
```

Expect something like **ಪಾನೀ**. It still sounds like the Hindi word *paani*.
[Translation](../translation/README.md) would instead give the Kannada
word **ನೀರು**.

Use **script names**, not languages. For Hindi written as पानी, the source
is `Devanagari`, not `Hindi`. See the [quick reference](../../REFERENCE.md).
If the request fails, check both names and the direction of conversion.

[transliterate.py](transliterate.py) posts a JSON object containing
`inputText`, `inputScript` and `outputScript` to `/v1/transliterate` and
prints the plain-text response.
