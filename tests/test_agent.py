"""Offline checks for the public API profile and independently installed skill."""
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

from contracts import PATHS, ROOT, SAMPLES, UPLOADS

SKILL = ROOT / ".agents/skills/bhashini-api"
VALIDATOR = Path("scripts/validate.py")
validate = runpy.run_path(str(SKILL / VALIDATOR))["validate"]


def read(name):
    return json.loads((SKILL / "contracts" / (name + ".json")).read_bytes())


def sample(name):
    return json.loads((SAMPLES / "requests" / (name + ".json")).read_bytes())


class AgentTests(unittest.TestCase):
    def test_generated_contracts_are_current(self):
        subprocess.run([sys.executable, "-B", "contracts/generate.py"], cwd=ROOT, check=True)
        api = json.loads((ROOT / "contracts/public-api.json").read_bytes())
        rest, streams = read("openapi"), read("asyncapi")
        paths = {"/v1/" + path for path in PATHS.values()} | {"/v1/normalize"}
        self.assertEqual(set(api["rest"]), paths)
        self.assertEqual(set(rest["paths"]), paths)
        self.assertEqual(rest["servers"], [{"url": "https://tts.bhashini.ai"}])
        self.assertEqual(rest["security"], [{"ApiKey": []}])
        self.assertEqual(rest["components"]["securitySchemes"]["ApiKey"],
                         {"type": "apiKey", "in": "header", "name": "X-API-KEY"})
        self.assertEqual(api["streams"], {"tts": "/stream/tts", "stt": "/stt/stream"})
        self.assertEqual({k: c["address"] for k, c in streams["channels"].items()}, api["streams"])
        self.assertEqual(streams["servers"]["production"]["protocol"], "wss")
        self.assertEqual(streams["servers"]["production"]["host"], "tts.bhashini.ai")
        for doc in (rest, streams, api):
            self.assertNotRegex(json.dumps(doc).lower(), r"deepdub|/inference|/internal|rp_p_cap|authorization|/website")
        for name, spec in streams["channels"].items():
            events = set()
            for ref in streams["operations"]["send" + name.upper()]["messages"]:
                message = spec["messages"][ref["$ref"].split("/")[-1]]
                if message["contentType"] == "application/json":
                    events.update(message["payload"]["properties"]["event"]["enum"])
                for example in message.get("examples", []):
                    validate(spec["address"], example["payload"])
            self.assertEqual(events, set(api["enums"][name.capitalize() + "WebSocketEvent"]))

    def test_catalogs_match_reference(self):
        languages = read("languages")
        scripts = languages["languageScripts"]
        self.assertEqual(len(scripts), 29)
        self.assertEqual(set(scripts.values()), set(languages["scripts"]))
        guide = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
        for language, script in re.findall(r"^\| `(\w+)` \| `(\w+)` \|$", guide, re.M):
            self.assertEqual(scripts[language], script)
        voices = read("voices")
        table = guide.split("### TTS v1 voices")[1].split("## Setup checks")[0]
        v1 = {}
        for group, cells in re.findall(r"^\| ([A-Za-z, ]+) \| (`.*) \|$", table, re.M):
            for language in group.split(", "):
                v1[language] = sorted(re.findall(r"`(\w+)`", cells))
        self.assertEqual(v1, voices["v1"]["byLanguage"])
        catalog = voices["catalog"]["voices"]
        self.assertEqual(len(catalog), 51)
        self.assertEqual(sum(len(v["styles"]) for v in catalog.values()), 196)
        for name, voice in catalog.items():
            self.assertIn(voice["nativeLanguage"], scripts)
            for style in voice["styles"]:
                validate("/v1/synthesize", dict(sample("tts"), voiceName=name, voiceStyle=style))

    def test_all_rest_requests_and_response_media(self):
        expected = {"translate": "text/plain", "transliterate": "text/plain", "normalize": "text/plain",
                    "batch": "application/json", "tts": "audio/mpeg", "translate-speak": "audio/mpeg",
                    "document": "application/octet-stream", "pdf": "application/pdf", "asr": "application/json",
                    "ocr": "application/xml"}
        for task, slug in dict(PATHS, normalize="normalize").items():
            path = "/v1/" + slug
            with self.subTest(task=task):
                operation = read("openapi")["paths"][path]["post"]
                self.assertIn(expected[task], operation["responses"]["200"]["content"])
                if task in UPLOADS:
                    filename, _, fields = UPLOADS[task]
                    body = dict(fields, file=filename)
                elif task == "pdf":
                    body = (SAMPLES / "documents/scan.xml").read_text(encoding="utf-8")
                elif task == "normalize":
                    body = operation["requestBody"]["content"]["application/json"]["example"]
                else:
                    body = sample(task)
                validate(path, body)

    def test_only_v1_is_available_for_public_recognition(self):
        self.assertNotIn("/v2/asr", read("openapi")["paths"])
        for spec in ("openapi", "asyncapi"):
            doc = read(spec)
            schemas = doc["components"]["schemas"]
            for field, value in (("AsrModelType", "v1"), ("AsrTranscriptionMode", "Native")):
                self.assertEqual(schemas[field], {"type": "string", "enum": [value], "default": value})
        for path, body in [("/v1/asr", {"file": "clip.wav", "language": "Hindi"}),
                           ("/stt/stream", {"event": "start", "language": "Auto"})]:
            validate(path, body)
            # The public client contract omits even the server's compatibility inputs.
            for model in ("v1", "v2", "unsupported-model"):
                with self.subTest(path=path, model=model), self.assertRaises(ValueError):
                    validate(path, dict(body, model=model))
            for mode in ("Native", "unsupported-mode"):
                with self.subTest(path=path, mode=mode), self.assertRaises(ValueError):
                    validate(path, dict(body, transcriptionMode=mode))

    def test_reject_mistakes_without_requiring_credentials(self):
        for path, body in [
            ("/v1/translate", dict(sample("translate"), outputLanguage="Auto")),
            ("/v1/translate", dict(sample("translate"), **{"X-API-KEY": "no"})),
            ("/v1/translate/batch", []),
            ("/v1/translate/batch", {"inputs": sample("batch")}),
            ("/v1/transliterate", {"inputText": "x", "outputScript": "Kannada"}),
            ("/v1/transliterate", dict(sample("transliterate"), inputScript="Hindi")),
            ("/v1/synthesize", dict(sample("tts"), speechRate=True)),
            ("/v1/synthesize", dict(sample("tts"), speechRate=0)),
            ("/v1/synthesize", dict(sample("tts"), voiceName="hi-m3")),
            ("/v1/synthesize", dict(sample("tts"), voiceName="Female1")),
            ("/v1/synthesize", dict(sample("tts"), ttsModelType="v3")),
            ("/v1/asr", {"language": "Hindi"}),
            ("/stream/tts", {"event": "Synthesize", "ttsInput": sample("tts"), "ttsModelType": "TTS v2"}),
            ("/stream/tts", {"event": "done"}),
            ("/stt/stream", {"event": "Stop"}),
            ("/stt/stream", {"event": "start", "language": "English", "inputEncoding": {"samplingRate": 44100}}),
            ("/stt/stream", {"event": "start", "language": "Hindi", "deepDubAuthorization": "no"}),
            ("/inference/synthesize", sample("tts")),
        ]:
            with self.subTest(path=path, body=body), self.assertRaises(ValueError):
                validate(path, body)

    def test_portable_skill_in_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = shutil.copytree(SKILL, Path(directory) / "skill")
            entry = (root / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(entry.startswith("---\nname: bhashini-api\ndescription: "))
            for guide in root.rglob("*.md"):
                text = guide.read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^)]+)\)", text):
                    if not link.startswith("https://"):
                        target = (guide.parent / link).resolve()
                        self.assertIn(root.resolve(), target.parents)
                        self.assertTrue(target.is_file(), link)
                for path, body in re.findall(r"POST (/v1/[^ :]+):\n\n```json\n(.*?)\n```", text, re.S):
                    validate(path, json.loads(body))
            for file, path in [("speech-synthesis", "/v1/synthesize"), ("speech-recognition", "/stt/stream"),
                               ("websocket", "/stream/tts")]:
                markdown = (root / "references" / (file + ".md")).read_text(encoding="utf-8")
                body = markdown.split("```json\n")[1].split("```")[0]
                result = subprocess.run([sys.executable, "-IB", str(root / VALIDATOR), path, "-"],
                                        cwd=directory, input=body.encode(), env={}, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            failure = subprocess.run([sys.executable, "-IB", str(root / VALIDATOR), "/v1/translate", "-"],
                                     cwd=directory, env={}, input=b'{"private":"secret","private":"secret"}',
                                     capture_output=True)
            self.assertEqual(failure.returncode, 1)
            self.assertNotIn(b"secret", failure.stderr + failure.stdout)

    def test_agent_index_points_to_local_files(self):
        index = (ROOT / "llms.txt").read_text(encoding="utf-8")
        prefix = "https://raw.githubusercontent.com/bhashini-ai/bhashini-api-examples/main/"
        links = re.findall(r"\]\(([^)]+)\)", index)
        self.assertIn(prefix + ".agents/skills/bhashini-api/SKILL.md", links)
        for url in links:
            self.assertTrue(url.startswith(prefix))
            self.assertTrue((ROOT / url[len(prefix):]).is_file(), url)
