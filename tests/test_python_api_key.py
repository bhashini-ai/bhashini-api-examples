"""Run each example offline, stopping at the HTTP or WebSocket boundary."""

import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1] / "python"
STREAM_TTS = "tts/websocket_tts.py"
EXAMPLES = {
    "tts/simple_tts.py": [],
    STREAM_TTS: ["--text", "Hello", "--lang", "Hindi", "--voice", "hi-f1"],
    "stt/ASRClient.py": [],
    "stt/ASRClientAsync.py": [],
    "stt/MicrophoneStreamingClient.py": [],
    "stt/stream_file.py": [],
}


class ConnectionAttempt(Exception):
    """Stop before opening a socket or starting microphone capture."""


class PythonKeyTests(unittest.TestCase):
    def run_example(self, example, key, extra=()):
        modules = {name: Mock() for name in (
            "requests", "httpx", "websockets", "soundfile", "librosa", "pyaudio"
        )}
        modules["websockets.exceptions"] = Mock(WebSocketException=ConnectionError)
        modules["soundfile"].read.return_value = (Mock(ndim=1), 16000)
        modules["websockets"].connect.side_effect = ConnectionAttempt
        modules["requests"].post.return_value.headers = {}
        modules["requests"].post.return_value.status_code = 200
        process = Mock(returncode=0)
        process.communicate.return_value = (b"audio", b"")

        async def encode(*args, **kwargs):
            async def communicate(**kwargs):
                return b"audio", b""
            return Mock(returncode=0, communicate=communicate)

        async def post(*args, **kwargs):
            return modules["requests"].post(*args, **kwargs)

        async def close():
            pass

        modules["httpx"].AsyncClient.return_value = Mock(post=post, aclose=close)
        self.modules = modules
        self.output = io.StringIO()
        path = str(ROOT / example)
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.dict(os.environ))
            os.environ.pop("BHASHINI_API_KEY", None)
            if key is not None:
                os.environ["BHASHINI_API_KEY"] = key
            stack.enter_context(patch.dict(sys.modules, modules))
            stack.enter_context(patch.object(sys, "argv", [path, *EXAMPLES[example], *extra]))
            stack.enter_context(patch.object(subprocess, "Popen", return_value=process))
            stack.enter_context(patch.object(asyncio, "create_subprocess_exec", encode))
            stack.enter_context(contextlib.redirect_stdout(self.output))
            stack.enter_context(contextlib.redirect_stderr(self.output))
            runpy.run_path(path, run_name="__main__")

    def test_missing_or_blank_key_stops_before_work(self):
        for example in EXAMPLES:
            for key in (None, "", "  "):
                with self.subTest(example=example, key=key):
                    with self.assertRaises(SystemExit) as exit:
                        self.run_example(example, key)
                    self.assertNotEqual(exit.exception.code, 0)
                    self.assertIn("BHASHINI_API_KEY", str(exit.exception) + self.output.getvalue())
                    for module in self.modules.values():
                        self.assertFalse(module.mock_calls)

    def test_key_passes_unchanged_to_each_transport(self):
        for key in ("ab" * 16, "bha_v1_" + "a" * 22 + "." + "b" * 43):
            for example in EXAMPLES:
                with self.subTest(example=example, length=len(key)):
                    if example in (STREAM_TTS, "stt/MicrophoneStreamingClient.py", "stt/stream_file.py"):
                        with self.assertRaises(ConnectionAttempt):
                            self.run_example(example, " " + key + " ")
                        connect = self.modules["websockets"].connect
                        self.assertEqual(connect.call_args[1]["subprotocols"], ["apikey." + key])
                    else:
                        self.run_example(example, " " + key + " ")
                        calls = self.modules["requests"].post.call_args_list
                        self.assertEqual(len(calls), 3 if "Async" in example else 1)
                        for _, kwargs in calls:
                            self.assertEqual(kwargs["headers"]["X-API-KEY"], key)
                    self.assertNotIn(key, self.output.getvalue())

    def test_removed_cli_option_does_not_echo_secret(self):
        for args in (["--api-key", "private-value"], ["--api-key=private-value"]):
            with self.assertRaises(SystemExit) as exit:
                self.run_example(STREAM_TTS, "environment-value", args)
            self.assertEqual(exit.exception.code, 2)
            self.assertIn("BHASHINI_API_KEY", self.output.getvalue())
            self.assertNotIn("private-value", self.output.getvalue())
            self.modules["websockets"].connect.assert_not_called()

    def test_speech_options_without_editing_source(self):
        self.run_example("tts/simple_tts.py", "offline",
                         ["--text", "Welcome", "--language", "English", "--voice", "Female1"])
        request = self.modules["requests"].post.call_args.kwargs
        self.assertEqual(json.loads(request["data"]), {
            "text": "Welcome", "language": "English", "voiceName": "Female1",
        })

    def test_async_recording_defaults_and_custom_selection(self):
        for names, args in [
            (["Telugu", "Hindi", "Kannada"], []),
            (["Hindi", "Telugu"], ["--recording", "Hindi", str(ROOT.parent / "samples/audio/hindi.wav"),
                                   "--recording", "Telugu", str(ROOT.parent / "samples/audio/telugu.wav")]),
        ]:
            self.run_example("stt/ASRClientAsync.py", "offline", args)
            calls = self.modules["requests"].post.call_args_list
            self.assertEqual([call.kwargs["data"]["language"] for call in calls], names)
            files = self.modules["soundfile"].read.call_args_list
            self.assertEqual([Path(call.args[0]).stem for call in files], [name.lower() for name in names])

    def test_async_missing_recording_prevents_partial_submission(self):
        with self.assertRaisesRegex(SystemExit, "recording"):
            self.run_example("stt/ASRClientAsync.py", "offline", [
                "--recording", "Hindi", str(ROOT.parent / "samples/audio/hindi.wav"),
                "--recording", "Kannada", str(ROOT / "missing.wav"),
            ])
        self.modules["httpx"].AsyncClient.assert_not_called()
