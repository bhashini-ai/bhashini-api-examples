# Working on Bhashini.ai examples

Start with [README.md](README.md) and the [integration skill](.agents/skills/bhashini-api/SKILL.md).
This file governs examples maintenance. Customers need only the portable skill,
not this file or the build tools.

- Keep existing CLI behavior and supported language coverage. Prefer the shared
  samples and test fixtures. Check each affected REST or WebSocket client,
  including cURL, Postman, Python, Java, Node.js, .NET, PHP, Go and the
  browser demo. Preserve intentional differences in transport coverage.
- Only document reviewed customer operations. Do not scrape or publish the
  entire backend index. Follow [contract maintenance](contracts/README.md)
  for changes to endpoints, request shapes, voices or language names.
  Keep the public profile aligned with the reviewed server snapshot.
  Check OpenAPI, AsyncAPI, catalogs and the portable validator together.
  Document public ASR as `POST /v1/asr` and model v1 only.
- Distinguish offline implementation from live use. Read `BHASHINI_API_KEY`
  on the backend, never from command-line arguments. Do not embed a key
  in browser code; keep the local demonstration separate from production.
- Never use a real key, live API, microphone or customer files for regression
  tests. Do not expose secrets in commands, examples, logs or WebSocket errors.
  Live use requires explicit permission and can spend credits.
- Run `python3 -B -m unittest discover -s tests` for documentation and contracts.
  With the [toolchains installed](tests/README.md), run `bash tests/run.sh`.
  Check generated contracts with `python3 -B contracts/generate.py` and
  run `node tests/check-specs.cjs` with the documented parsers installed.
  Report skipped checks. Keep the skill usable without the parent checkout.
