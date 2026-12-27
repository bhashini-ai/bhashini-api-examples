# Run the regression tests

Run from the repository root. Tests use synthetic credentials and fake
responses, never your API key, microphone or live credits.

## All clients

Use macOS or Linux with Bash, cURL, Python 3.11+, Node.js 22.7+, JDK 17+,
Maven, the .NET 10 SDK, PHP 8.2+ CLI with cURL and Go 1.26+ on your PATH.
The first setup downloads dependencies;
it does not contact Bhashini.ai. Use a virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install websockets==15.0.1
mvn -B -f java/pom.xml compile dependency:copy-dependencies
php --ri curl
go -C go mod download
go -C go mod verify
```

Then run the same offline command as [CI](../.github/workflows/examples.yml):

```sh
bash tests/run.sh
```

The runner executes both suites below, then [clients.py](clients.py). It
builds temporary copies using cached Maven and Go dependencies and the local
.NET SDK. Go module downloads and automatic toolchain switching are disabled
for this run. Only the copies point to HTTP and WebSocket servers on loopback. No
production endpoint override is required. The tests check multipart uploads,
JSON, response files, fragmented messages, final transcripts, failure and
no replay. PHP runs all nine REST tasks. Go runs the REST and WebSocket
suites, including Ctrl+C cancellation. Postman is checked as a collection,
not launched.

The Python suite also validates the [agent skill and public contracts](../contracts/README.md)
without installing the skill or loading a real API key. CI separately installs
the spec parsers and runs `node tests/check-specs.cjs` offline. To repeat the
parser check, use the pinned setup in the [workflow](../.github/workflows/examples.yml).

## Python examples

For just the Python unit tests, sample, Postman and documentation checks,
use Python 3.8 or newer. These tests use only the standard library.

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
