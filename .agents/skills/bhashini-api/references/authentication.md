# Authenticate from the backend

Read the full raw key from a secret store or BHASHINI_API_KEY. Support both
legacy 32-character and bha_v1_ keys. Don't enforce one length or use a masked
identifier. Fail locally if absent. Never ask for a key in chat.

- REST: set the X-API-KEY header to the raw key, not a Bearer token.
- WebSocket: use the client's subprotocol option to offer one string formed
  by prefixing the raw key with `apikey.` exactly once. Don't also set a
  manual protocol header.
- Keep TLS verification enabled. Use tts.bhashini.ai only, no credentials in
  URLs, and no automatic redirects. Redact headers, handshake protocols,
  exception bodies, recordings and text from logs and telemetry.

For browser/mobile products authenticate the user to their own backend.
Authorize and rate-limit operations there, then call the upstream API.
A local demo that accepts a developer's key is not a production pattern.
