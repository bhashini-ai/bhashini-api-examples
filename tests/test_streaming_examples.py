"""Exercise speech WebSocket clients with no socket, microphone or API credits."""

import asyncio
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, Mock, patch

from contracts import BATCH_INPUT


ROOT = Path(__file__).resolve().parents[1] / "python"
TTS = ["tts/websocket_tts.py", "--text", BATCH_INPUT[1], "--lang", "English", "--voice", "Female1"]
MIC = ["stt/MicrophoneStreamingClient.py"]
KEY = "bha_v1_" + "a" * 22 + "." + "b" * 43


class StreamingTests(unittest.TestCase):
    def setUp(self):
        self.socket = MagicMock(send=AsyncMock(), recv=AsyncMock())
        self.connect = MagicMock()
        self.connect.return_value.__aenter__.return_value = self.socket
        self.audio = Mock()
        self.stream = self.audio.open.return_value
        self.stream.read.return_value = b"pcm"
        self.output = io.StringIO()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)

    def run_client(self, command):
        modules = {
            "websockets": Mock(connect=self.connect),
            "websockets.exceptions": Mock(WebSocketException=ConnectionError),
            "pyaudio": Mock(PyAudio=Mock(return_value=self.audio)),
        }
        previous = Path.cwd()
        try:
            os.chdir(self.directory.name)
            with patch.dict(sys.modules, modules), patch.dict(os.environ, BHASHINI_API_KEY=KEY), \
                    patch.object(sys, "argv", command), redirect_stdout(self.output), redirect_stderr(self.output):
                runpy.run_path(str(ROOT / command[0]), run_name="__main__")
        finally:
            os.chdir(previous)
            self.assertNotIn(KEY, self.output.getvalue())

    def controls(self):
        return [json.loads(call.args[0]) for call in self.socket.send.await_args_list
                if isinstance(call.args[0], str)]

    def test_encodings_rate_and_original_mp3_defaults(self):
        for encoding, extension in (("MP3", "mp3"), ("WAV", "wav"), ("LINEAR16", "pcm")):
            self.connect.reset_mock()
            self.socket.reset_mock()
            self.socket.recv.side_effect = [b"first", b"second", '{"event":"done"}']
            options = [] if encoding == "MP3" else ["--encoding", encoding.lower(), "--speech-rate", "1.25"]
            self.run_client(TTS + options)
            self.connect.assert_called_once_with("wss://tts.bhashini.ai/stream/tts?encoding=" + encoding,
                                                 subprotocols=["apikey." + KEY])
            self.assertEqual(self.controls(), [{"event": "Synthesize", "ttsInput": {
                "text": BATCH_INPUT[1], "language": "English", "voiceName": "Female1", "voiceStyle": "Neutral",
                "speechRate": 1.25 if options else 1.0,
            }}])
            for index, expected in enumerate((b"first", b"second")):
                path = Path(self.directory.name) / f"chunk_{index}.{extension}"
                self.assertEqual(path.read_bytes(), expected)

    def test_model_is_inside_synthesize_input_with_voice_and_rate(self):
        for model, label in (("v2", "TTS v2"), ("v3", "TTS v3")):
            with self.subTest(model=model):
                self.connect.reset_mock()
                self.socket.reset_mock()
                self.socket.recv.side_effect = [b"speech", '{"event":"done"}']
                self.run_client(TTS + ["--voice", "en-kn-f1", "--style", "Book", "--model", model,
                                       "--encoding", "WAV", "--speech-rate", "0.85"])
                self.connect.assert_called_once_with("wss://tts.bhashini.ai/stream/tts?encoding=WAV",
                                                     subprotocols=["apikey." + KEY])
                self.assertEqual(self.controls(), [{"event": "Synthesize", "ttsInput": {
                    "text": BATCH_INPUT[1], "language": "English", "voiceName": "en-kn-f1", "voiceStyle": "Book",
                    "speechRate": 0.85, "ttsModelType": label,
                }}])

    def test_invalid_model_or_v1_voice_stops_before_connecting(self):
        for options in (["--model", "v4", "--voice", "en-kn-f1"], ["--model", "v2"],
                        ["--model", "v3", "--voice", "Male3"]):
            with self.subTest(options=options), self.assertRaises(SystemExit) as error:
                self.run_client(TTS + options)
            self.assertEqual(error.exception.code, 2)
        self.connect.assert_not_called()

    def test_cancellation_sends_stop_and_retains_completed_chunks(self):
        self.socket.recv.side_effect = [b"saved", asyncio.CancelledError()]
        with self.assertRaisesRegex(SystemExit, "cancelled"):
            self.run_client(TTS)
        self.assertEqual([msg["event"] for msg in self.controls()], ["Synthesize", "Stop"])
        self.assertEqual((Path(self.directory.name) / "chunk_0.mp3").read_bytes(), b"saved")
        self.connect.return_value.__aexit__.assert_awaited_once()

    def test_error_is_terminal_without_done_or_retry(self):
        self.socket.recv.side_effect = [json.dumps({"event": "error", "error": "invalid_request", "message": KEY})]
        with self.assertRaisesRegex(SystemExit, "Invalid synthesis") as error:
            self.run_client(TTS)
        self.assertNotIn(KEY, str(error.exception))
        self.socket.recv.assert_awaited_once()
        self.connect.assert_called_once()
        self.assertNotIn("Synthesis complete", self.output.getvalue())

    def test_incomplete_or_invalid_stream_does_not_report_success(self):
        for message in (ConnectionError(KEY), asyncio.TimeoutError(), "not JSON", '{"event":"done"}'):
            self.socket.recv.side_effect = [message]
            with self.assertRaises(SystemExit) as error:
                self.run_client(TTS)
            self.assertNotIn(KEY, str(error.exception))
        self.assertNotIn("Synthesis complete", self.output.getvalue())

    def test_invalid_options_prevent_connections(self):
        for command in (TTS + ["--speech-rate", "0"], TTS + ["--speech-rate", "nan"],
                        TTS + ["--speech-rate", "inf"], TTS + ["--encoding", "ogg"],
                        MIC + ["--translate-to", "Kannada"], MIC + ["--translate-to", "Auto"]):
            with self.assertRaises(SystemExit):
                self.run_client(command)
        self.connect.assert_not_called()
        self.audio.open.assert_not_called()

    def test_dictation_does_not_request_translation_by_default(self):
        self.socket.__aiter__.return_value = ['{"transcript":"Hello","isFinal":true}']
        self.run_client(MIC)
        start, = self.controls()
        self.assertEqual(start["language"], "Kannada")
        self.assertNotIn("translateToLanguage", start)
        self.assertIn("Hello", self.output.getvalue())
        self.stream.close.assert_called_once()
        self.audio.terminate.assert_called_once()

    def test_live_translation_keeps_source_and_target_together(self):
        self.socket.__aiter__.return_value = [
            '{"event":"speech_start"}',
            '{"transcript":"ನಮ","translatedTranscript":"interim","isFinal":false}',
            '{"transcript":"ನಮಸ್ಕಾರ","translatedTranscript":"Hello","isFinal":true}',
        ]
        self.run_client(MIC + ["--language", "Kannada", "--translate-to", "English"])
        self.connect.assert_called_once_with("wss://tts.bhashini.ai/stt/stream", max_size=None,
                                             subprotocols=["apikey." + KEY])
        start, = self.controls()
        self.assertEqual(start["event"], "start")
        self.assertEqual(start["language"], "Kannada")
        self.assertEqual(start["translateToLanguage"], "English")
        self.assertEqual(start["inputEncoding"]["samplingRate"], 16000)
        self.assertIn("Kannada: ನಮಸ್ಕಾರ  |  English: Hello", self.output.getvalue())
        self.assertNotIn("interim", self.output.getvalue())
        self.stream.stop_stream.assert_called_once()
        self.audio.terminate.assert_called_once()

    def test_terminal_displays_interim_and_final_translations(self):
        self.output.isatty = lambda: True
        self.socket.__aiter__.return_value = [
            '{"transcript":"Hello","translatedTranscript":"नमस्ते","isFinal":false}',
            '{"transcript":"Hello!","translatedTranscript":"नमस्ते!","isFinal":true}',
        ]
        self.run_client(MIC + ["--language", "English", "--translate-to", "Hindi"])
        self.assertIn("English: Hello  |  Hindi: नमस्ते\r", self.output.getvalue())
        self.assertIn("English: Hello!  |  Hindi: नमस्ते!\n", self.output.getvalue())

    def test_stt_service_error_releases_microphone(self):
        self.socket.__aiter__.return_value = [json.dumps({"error": KEY})]
        with self.assertRaisesRegex(SystemExit, "Speech stream failed"):
            self.run_client(MIC + ["--translate-to", "English"])
        self.stream.close.assert_called_once()
        self.audio.terminate.assert_called_once()
