# Use the public contracts

The [portable skill](../.agents/skills/bhashini-api/SKILL.md) contains its own
contracts. You can also use them directly without installing Codex.

| File | Purpose |
| --- | --- |
| [OpenAPI 3.0](../.agents/skills/bhashini-api/contracts/openapi.json) | Nine public REST operations, request bodies, authentication and response media types |
| [AsyncAPI 3.0](../.agents/skills/bhashini-api/contracts/asyncapi.json) | Two WebSocket protocols from the client perspective, including controls, audio and failures |
| [Languages](../.agents/skills/bhashini-api/contracts/languages.json) | Language names, script mappings and Auto detection |
| [Voices](../.agents/skills/bhashini-api/contracts/voices.json) | TTS v1 names by language and the shared TTS v2/v3 voice and style catalog |

These are reviewed integration profiles, not the complete server index.
They use canonical spellings and the streaming examples' PCM format. A valid
name doesn't guarantee every language pair, model or voice is available.
The speech catalog describes published samples, not a live inventory.

## Check a request without a key

Run from the repository root with Python 3.8 or newer. These commands don't
contact the service or read credentials.

```sh
python3 -B .agents/skills/bhashini-api/scripts/validate.py /v1/synthesize samples/requests/tts.json
printf '%s' '{"event":"stop"}' | python3 -B .agents/skills/bhashini-api/scripts/validate.py /stt/stream -
```

Use a path without host or query. For multipart, pass a JSON manifest such as
`{"file":"clip.wav","language":"Telugu"}` rather than uploading the file.
For OCR to PDF, supply saved XML. The [validator](../.agents/skills/bhashini-api/scripts/validate.py)
checks request shapes and supported catalog combinations, not media, XML
validity, billing, live availability or the full conversation.

## Maintain the contracts

1. Compare [public-api.json](public-api.json) with the reviewed backend snapshot
   `docs/public-api.json`. They must match byte for byte. Never copy a server
   index or import unreviewed private routes. Coordinate changes in both repos.
2. Review the explicit operation list, required fields, responses and message
   semantics in [generate.py](generate.py). Reflection alone cannot detect
   changes to response bodies constructed in code. Update the [reference](../REFERENCE.md),
   samples, skill and offline fixtures together. The reference's public v2/v3
   table drives the voice catalog; verify it against the published UI voice list.
3. Regenerate, review the diff and run the [offline tests](../tests/README.md).

```sh
python3 -B contracts/generate.py --write
python3 -B contracts/generate.py
python3 -B -m unittest discover -s tests
```

The second command checks without writing. CI checks the generated files,
local skill links, sample requests, Postman bodies, CLI traffic, documentation
and spec syntax. Updating this checkout does not update an installed skill.
