# Errors, retries and usage

Set bounded connection, read and idle timeouts. Cancel outstanding work on
disconnect. Check status and content type before decoding or saving output.
Write to a new temporary file and publish only a complete, verified response.
Keep partial stream output separate and marked incomplete.

| Signal | Action |
| --- | --- |
| 400 or 415 | Check the request schema, media type, script, model and voice/style. |
| 401 | Check key configuration and expiry without displaying it. |
| 402 or 403 | Check plan, permission and available credits. Do not loop. |
| 429, 5xx, timeout or interrupted connection | Record a sanitized operation ID, preserve output and reconcile usage before retrying. |
| WebSocket error or premature close | Stop sending, release resources and report incomplete work. |

Don't assume errors are JSON. Never replay a potentially billable request just
because no response arrived. Where OpenAPI lists Idempotency-Key, use a unique
opaque ID per logical operation. Preserve it for that operation only. This
isn't a guarantee of cached results or safe automatic replay.

Synthesis, translation and transliteration use character counts. Recognition
uses audio seconds rounded up and OCR uses pages. Combined operations can
incur both charges. Don't estimate prices from examples. Only run an approved
live smoke test once, using authorized data.
