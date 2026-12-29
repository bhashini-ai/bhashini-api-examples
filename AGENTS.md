# Maintaining the Bhashini.ai examples

Start with the [README](README.md). The [integration skill](.agents/skills/bhashini-api/SKILL.md)
must work on its own, without this checkout or its build tools.

## Keep clients and contracts aligned

- Preserve CLI behavior, language coverage and intentional REST/WebSocket
  differences. Reuse samples and fixtures across affected cURL, Postman,
  Python, Java, Node.js, .NET, PHP, Go and browser examples.
- Follow [contract maintenance](contracts/README.md) for endpoints, requests,
  voices and languages. Match the reviewed public snapshot, never scrape or
  publish the backend index. Check OpenAPI, AsyncAPI, catalogs and the portable
  validator together. Public ASR uses `POST /v1/asr` and model v1 only.

## Test offline

- Use synthetic keys, responses and files. Never use a real key, live API,
  microphone or customer data in tests. Live calls require explicit permission
  and can spend credits.
- Read `BHASHINI_API_KEY` on the backend. Never put secrets in arguments,
  examples, browser code, logs or WebSocket errors. The local browser demo
  is not a production credential flow.
- Run `python3 -B -m unittest discover -s tests` for docs and contracts and
  `python3 -B contracts/generate.py` to check generated files. Follow the
  [offline test guide](tests/README.md) for `bash tests/run.sh` and the separate
  `node tests/check-specs.cjs` parser check. Report skipped checks.
