# Working on Bhashini.ai examples

Start with [README.md](README.md) and the [integration skill](.agents/skills/bhashini-api/SKILL.md).
This file governs examples maintenance. Customers need only the portable skill,
not this file or the build tools.

- Keep existing CLI behavior and supported language coverage. Prefer the shared
  samples and test fixtures. Keep Postman and Python examples in sync.
- Only document reviewed customer operations. Do not scrape or publish the
  entire backend index. Follow [contract maintenance](contracts/README.md)
  for any change to endpoints, request shapes, voices or language names.
- Never use a real key, live API, microphone or customer files for regression
  tests. Do not expose secrets in commands, examples, logs or WebSocket errors.
  Live use requires explicit permission and can spend credits.
- Run `python3 -B -m unittest discover -s tests` for documentation and contracts.
  With the [toolchains installed](tests/README.md), run `bash tests/run.sh`.
  Report skipped checks. Keep the skill usable without the parent checkout.
