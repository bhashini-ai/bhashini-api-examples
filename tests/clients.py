"""Run actual CLIs against loopback only. Requires the tools in tests/README.md."""

from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave

from websockets.sync.server import serve

from contracts import BATCH_HINDI, KANNADA_TRANSLITERATION, QUICKSTART_HINDI, ROOT, PATHS, SAMPLES, UPLOADS


KEY = "bha_v1_" + "a" * 22 + "." + "b" * 43
REPLIES = {
    "translate": ("text/plain", QUICKSTART_HINDI.encode(), None),
    "transliterate": ("text/plain", KANNADA_TRANSLITERATION.encode(), None),
    "batch": ("application/json", json.dumps({"translatedSentences": BATCH_HINDI}, ensure_ascii=False).encode(), None),
    "asr": ("application/json", b'{"text":"hello"}', None),
    "document": ("text/html", b"<p>hello</p>", "translated.html"),
    "tts": ("audio/mpeg", b"ID3audio", "tts.mp3"),
    "translate-speak": ("audio/mpeg", b"ID3translated", "translate-speak.mp3"),
    "ocr": ("application/xml", b"<document/>", "notice.xml"),
    "pdf": ("application/pdf", b"%PDF-1.4", "searchable.pdf"),
}


class HttpFixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.server.requests.append((self.path, self.headers, body))
        status, mime, response = self.server.reply
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        if status == 307:
            self.send_header("Location", "/unexpected")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


class Clients(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), HttpFixture)
        cls.http.requests = []
        cls.addClassCleanup(cls.http.server_close)
        cls.ws = serve(cls.handle_stream, "127.0.0.1", 0, subprotocols=["apikey." + KEY])
        for server in (cls.http, cls.ws):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            cls.addClassCleanup(server.shutdown)

        # No runtime URL override that could send a customer's key to another host.
        for directory in ("nodejs", "java", "dotnet", "go", "php", "curl", "python/stt"):
            for src in (ROOT / directory).rglob("*"):
                if src.suffix not in {".mjs", ".java", ".cs", ".csproj", ".sh", ".py", ".xml",
                                      ".go", ".mod", ".sum", ".php"}:
                    continue
                relative = src.relative_to(ROOT)
                if {"target", "bin", "obj"} & set(relative.parts):
                    continue
                path = cls.root / relative
                path.parent.mkdir(exist_ok=True, parents=True)
                code = src.read_text(encoding="utf-8")
                code = code.replace("https://tts.bhashini.ai", f"http://127.0.0.1:{cls.http.server_port}")
                code = code.replace("wss://tts.bhashini.ai", f"ws://127.0.0.1:{cls.ws.socket.getsockname()[1]}")
                if "tts.bhashini.ai" in code:
                    raise ValueError("Unmapped production origin")
                path.write_text(code, encoding="utf-8")
        cls.env = dict(os.environ, BHASHINI_API_KEY=KEY, NO_PROXY="*", no_proxy="*",
                       GOPROXY="off", GOTOOLCHAIN="local", GOWORK="off",
                       DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true")
        for cmd in (["mvn", "-o", "-q", "-f", "java/pom.xml", "compile", "dependency:copy-dependencies"],
                    ["dotnet", "build", "dotnet", "--source", str(cls.root), "-p:NuGetAudit=false"],
                    ["go", "-C", "go", "build", "-mod=readonly", "-o", "bhashini", "."],
                    ["php", "-l", "php/example.php"]):
            subprocess.run(cmd, cwd=cls.root, env=cls.env, check=True, timeout=120)
        cls.languages = {
            "Node": ["node", str(cls.root / "nodejs/example.mjs")],
            "Java": ["java", "-cp", os.pathsep.join(str(cls.root / "java/target" / folder)
                                                   for folder in ("classes", "dependency/*")), "Example"],
            ".NET": ["dotnet", str(cls.root / "dotnet/bin/Debug/net10.0/Examples.dll")],
            "Go": [str(cls.root / "go/bhashini")],
        }
        cls.rest = {**cls.languages, "PHP": ["php", str(cls.root / "php/example.php")],
                    "curl": ["bash", str(cls.root / "curl/run.sh")]}
        cls.streams = {**cls.languages, "Python": [sys.executable, "-B", str(cls.root / "python/stt/stream_file.py")]}

    @classmethod
    def handle_stream(cls, socket):
        initial = json.loads(socket.recv(timeout=5))
        record = [socket.request.path, socket.subprotocol, initial]
        cls.messages.append(record)
        if cls.scenario == "error":
            socket.send(json.dumps({"event": "error", "error": KEY}))
        elif initial["event"] == "Synthesize":
            socket.send([b"first", b" chunk"])
            if cls.scenario == "cancel":
                record.append(json.loads(socket.recv(timeout=10)))
                cls.stopped.set()
            elif cls.scenario != "interrupt":
                socket.send(b"second")
                socket.send(['{"event":', '"done"}'])
        else:
            while True:
                frame = socket.recv(timeout=5)
                if isinstance(frame, str):
                    record.append(json.loads(frame))
                    break
                record.append(frame)
                socket.send('{"transcript":"interim","isFinal":false}')
            if cls.scenario != "interrupt":
                result = {"transcript": "final", "isFinal": True}
                if "translateToLanguage" in initial:
                    result["translatedTranscript"] = "hello"
                socket.send(json.dumps(result))

    def launch(self, cmd, *args, success=True, key=KEY):
        self.http.requests.clear()
        type(self).messages = []
        result = subprocess.run([*cmd, *args], cwd=self.work, env=dict(self.env, BHASHINI_API_KEY=key),
                                capture_output=True, text=True, timeout=20)
        self.assertNotIn(KEY, result.stderr + result.stdout)
        self.assertEqual(result.returncode == 0, success, (result.stderr, result.stdout))
        return result.stdout

    def setUp(self):
        self.work = Path(tempfile.mkdtemp(dir=self.root))
        (self.work / "samples").symlink_to(SAMPLES, target_is_directory=True)
        type(self).scenario = "ok"

    def check_upload(self, headers, data, expected, mime, fields):
        message = BytesParser(policy=default).parsebytes(
            b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + data)
        parts = {part.get_param("name", header="Content-Disposition"): part for part in message.iter_parts()}
        file = parts.pop("file")
        self.assertTrue(file.get_filename())
        self.assertEqual(file.get_content_type(), mime)
        self.assertEqual(file.get_payload(decode=True), (SAMPLES / expected).read_bytes())
        self.assertEqual({name: part.get_payload(decode=True).decode() for name, part in parts.items()}, fields)

    def test_rest(self):
        for name, cmd in self.rest.items():
            for task, path in PATHS.items():
                with self.subTest(client=name, task=task):
                    mime, response, output = REPLIES[task]
                    self.http.reply = (200, mime, response)
                    stdout = self.launch(cmd, task)
                    (url, headers, data), = self.http.requests
                    self.assertEqual(url, "/v1/" + path)
                    self.assertEqual(headers.get_all("X-API-KEY"), [KEY])
                    if task in UPLOADS:
                        self.check_upload(headers, data, *UPLOADS[task])
                    elif task == "pdf":
                        self.assertEqual(headers.get_content_type(), "application/xml")
                        self.assertEqual(data, (SAMPLES / "documents/scan.xml").read_bytes())
                    else:
                        self.assertEqual(headers.get_content_type(), "application/json")
                        self.assertEqual(json.loads(data), json.loads((SAMPLES / "requests" / (task + ".json")).read_bytes()))
                    if output:
                        saved = self.work / output
                        self.assertEqual(saved.read_bytes(), response)
                        self.launch(cmd, task, success=False)
                        self.assertFalse(self.http.requests)
                        self.assertEqual(saved.read_bytes(), response)
                        saved.unlink()
                    elif task == "batch":
                        lines = json.loads(stdout)["translatedSentences"] if name == "curl" else stdout.splitlines()
                        self.assertEqual(lines, BATCH_HINDI)
                    elif task == "transliterate":
                        self.assertEqual(stdout.strip(), KANNADA_TRANSLITERATION)
                    else:
                        self.assertIn("hello" if task == "asr" else response.decode(), stdout)

    def test_custom_rest_inputs(self):
        request = {"inputText": "Welcome", "inputLanguage": "English", "outputLanguage": "Kannada"}
        custom = self.work / "my request.json"
        custom.write_text(json.dumps(request), encoding="utf-8")
        invalid = self.work / "invalid.json"
        invalid.write_text("{", encoding="utf-8")
        for name, cmd in self.rest.items():
            if name == "curl":  # The shell walkthrough uses fixed files.
                continue
            with self.subTest(client=name):
                self.http.reply = (200, "text/plain", "ಸ್ವಾಗತ".encode())
                stdout = self.launch(cmd, "translate", custom.name)
                self.assertIn("ಸ್ವಾಗತ", stdout)
                (path, _, body), = self.http.requests
                self.assertEqual(path, "/v1/translate")
                self.assertEqual(json.loads(body), request)
                self.launch(cmd, "translate", invalid.name, success=False)
                self.assertFalse(self.http.requests)

                self.http.reply = (200, "application/json", b'{"text":"hello"}')
                self.launch(cmd, "asr", "samples/audio/kannada.wav", "Kannada")
                (path, headers, body), = self.http.requests
                self.assertEqual(path, "/v1/asr")
                self.check_upload(headers, body, "audio/kannada.wav", "audio/wav", {"language": "Kannada"})

    def test_rest_rejects_errors_without_replay(self):
        for name, cmd in self.rest.items():
            with self.subTest(client=name):
                self.launch(cmd, "translate", success=False, key="")
                self.assertFalse(self.http.requests)
                for status in (401, 402, 307, 200):
                    self.http.reply = (status, "text/html", KEY.encode())
                    self.launch(cmd, "tts", success=False)
                    self.assertEqual(len(self.http.requests), 1)
                    self.assertFalse((self.work / "tts.mp3").exists())

    def test_stream_synthesis(self):
        for name, cmd in self.languages.items():
            for scenario in ("ok", "error", "interrupt"):
                with self.subTest(client=name, scenario=scenario):
                    type(self).scenario = scenario
                    request = "samples/requests/translate-speak.json"
                    self.launch(cmd, "stream-tts", request, "WAV", success=scenario == "ok")
                    (path, protocol, initial), = self.messages
                    self.assertEqual(path, "/stream/tts?encoding=WAV")
                    self.assertEqual(protocol, "apikey." + KEY)
                    self.assertEqual(initial, {"event": "Synthesize", "ttsInput": json.loads((ROOT / request).read_bytes())})
                    chunks = self.work / "chunks"
                    if scenario != "error":
                        self.assertEqual((chunks / "chunk_0.wav").read_bytes(), b"first chunk")
                    if scenario == "ok":
                        self.assertEqual((chunks / "chunk_1.wav").read_bytes(), b"second")
                    shutil.rmtree(chunks)

    def test_ctrl_c_sends_stop_and_preserves_first_chunk(self):
        type(self).scenario = "cancel"
        for name, cmd in self.languages.items():
            with self.subTest(client=name):
                type(self).stopped = threading.Event()
                type(self).messages = []
                chunks = self.work / "chunks"
                first = chunks / "chunk_0.mp3"
                with subprocess.Popen([*cmd, "stream-tts"], cwd=self.work, env=self.env,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
                    try:
                        limit = time.monotonic() + 8
                        while not first.exists() and process.poll() is None and time.monotonic() < limit:
                            time.sleep(0.02)
                        self.assertTrue(first.exists())
                        process.send_signal(signal.SIGINT)
                        stdout, stderr = process.communicate(timeout=8)
                        self.assertNotIn(KEY.encode(), stdout + stderr)
                        self.assertTrue(self.stopped.wait(2))
                        self.assertEqual(self.messages[0][2], {
                            "event": "Synthesize", "ttsInput": json.loads((SAMPLES / "requests/tts.json").read_bytes()),
                        })
                        self.assertEqual(self.messages[-1][-1], {"event": "Stop"})
                        self.assertEqual(first.read_bytes(), b"first chunk")
                    finally:
                        if process.poll() is None:
                            process.kill()
                        if chunks.exists():
                            shutil.rmtree(chunks)

    def test_stream_transcription(self):
        pcm = b"\x12\x34" * 16123
        with wave.open(str(self.work / "clip.wav"), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(pcm)
        for name, cmd in self.streams.items():
            for scenario, target in (("ok", "English"), ("ok", None), ("interrupt", None)):
                with self.subTest(client=name, scenario=scenario, target=target):
                    type(self).scenario = scenario
                    args = (["clip.wav", "--language", "Telugu"] if name == "Python"
                            else ["stream-stt", "clip.wav", "Telugu"])
                    if target:
                        args += ["--translate-to", target] if name == "Python" else [target]
                    stdout = self.launch(cmd, *args, success=scenario == "ok")
                    (path, protocol, start, first, last, stop), = self.messages
                    self.assertEqual(path, "/stt/stream")
                    self.assertEqual(protocol, "apikey." + KEY)
                    self.assertEqual(start, {"event": "start", "language": "Telugu", "useVad": False,
                                            "inputEncoding": {"encoding": "linear16", "samplingRate": 16000,
                                                              "bitsPerSample": 16, "numChannels": 1,
                                                              "isSigned": True, "isBigEndian": False},
                                            **({"translateToLanguage": target} if target else {})})
                    self.assertEqual(first, pcm[:32000])
                    self.assertEqual(last, pcm[32000:])
                    self.assertEqual(stop, {"event": "stop"})
                    self.assertIn("Interim: interim", stdout)
                    if scenario == "ok":
                        self.assertIn("Final: final", stdout)
                    if target:
                        self.assertIn("Translation: hello", stdout)
            args = [] if name == "Python" else ["stream-stt"]
            self.launch(cmd, *args, "samples/audio/kannada.wav", success=False)
            self.assertFalse(self.messages)


if __name__ == "__main__":
    unittest.main(verbosity=2)
