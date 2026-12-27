#!/usr/bin/env bash
# Dependency setup is separate. Nothing in this run needs a real API key.
set -euo pipefail
cd "$(dirname "$0")/.."
unset BHASHINI_API_KEY
python3 -B -m unittest discover -s tests
node --test tests/streaming-speech-client.test.mjs
python3 -B tests/clients.py
