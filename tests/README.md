# Run the regression tests

Run the commands from the repository root, not from `tests/`. Both suites
use synthetic credentials and mock the API and microphone. They run offline
without a real API key, speech packages or credits.

## Python examples

Use Python 3.8 or newer. The tests use only the standard library.

**macOS or Linux**

```sh
python3 -B -m unittest discover -s tests
```

**Windows**

```powershell
py -3 -B -m unittest discover -s tests
```

Look for `OK` after the test count. This suite also checks documentation
links, example commands and sample files.

## Browser demo

Use Node.js 22.7 or newer. No npm install, browser or local server is needed.

```sh
node --test tests/streaming-speech-client.test.mjs
```

Check that the summary reports zero failures. These tests cover the
[streaming speech client](../web-app/streaming-speech-client.js), not live
transcription.
