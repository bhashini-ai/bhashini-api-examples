"""Exercise the command-line examples without credentials or network access."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from contracts import BATCH_HINDI, BATCH_INPUT, KANNADA_TRANSLATION, KANNADA_TRANSLITERATION

ROOT = Path(__file__).resolve().parents[1] / "python"
TRANSLATE = ["translation/translate.py", "--text", BATCH_HINDI[1], "--source", "Hindi", "--target", "Kannada"]
TRANSLITERATE = ["transliteration/transliterate.py", "--text", BATCH_HINDI[1],
                 "--source", "Devanagari", "--target", "Kannada"]
OCR = "ocr/ocr.py"
BATCH = ["translation/translate_batch.py", "--source", "English", "--target", "Hindi",
         "--text", BATCH_INPUT[0], "--text", BATCH_INPUT[1]]
DOCUMENT = "translation/translate_document.py"
TEXT_PDF = "ocr/text_pdf.py"
KEYS = ("ab" * 16, "bha_v1_" + "a" * 22 + "." + "b" * 43)
XML = """<document xmlns="http://mile.ee.iisc.ernet.in/schemas/ocr_output">
  <page><block>
    <line><word unicode="Hello"/><word unicode="world"/></line>
    <line><word unicode="ನೀರು"/></line>
  </block></page>
  <page><block><line><word unicode="पानी"/></line></block></page>
</document>""".encode()


class RequestError(Exception):
    pass


class RestExampleTests(unittest.TestCase):
    def setUp(self):
        self.post = Mock()
        self.requests = SimpleNamespace(post=self.post, RequestException=RequestError)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.scan = Path(directory.name) / "my scan.PDF"
        self.scan.write_bytes(b"mock PDF")
        self.xml = self.scan.with_suffix(".xml")
        self.xml.write_bytes(XML)
        self.output_pdf = self.scan.with_name("result.pdf")
        self.document_command = [DOCUMENT, str(self.scan), "--source", "Auto", "--target", "Kannada",
                                 "--output", str(self.output_pdf)]
        self.pdf_command = [TEXT_PDF, str(self.xml), "--output", str(self.output_pdf)]
        self.mp3 = self.scan.with_name("speech.mp3")
        self.speech_command = ["tts/translate_and_synthesize.py", "--text", KANNADA_TRANSLATION,
                               "--source", "Kannada", "--target", "English", "--output", str(self.mp3)]

    def run_example(self, command, key=KEYS[0]):
        script, *args = command
        output = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", write_through=True)
        self.stdout = output
        self.addCleanup(output.close)
        with patch.dict(os.environ), patch.dict(sys.modules, {"requests": self.requests}), \
                patch.object(sys, "argv", [script, *args]), redirect_stdout(output):
            if key is None:
                os.environ.pop("BHASHINI_API_KEY", None)
            else:
                os.environ["BHASHINI_API_KEY"] = key
            runpy.run_path(str(ROOT / script), run_name="__main__")
        return output.buffer.getvalue()

    def check_request(self, endpoint, key, **headers):
        self.post.assert_called_once()
        args, kwargs = self.post.call_args
        self.assertEqual(args, ("https://tts.bhashini.ai/v1/" + endpoint,))
        self.assertEqual(kwargs["headers"], {"X-API-KEY": key, **headers})
        self.assertFalse(kwargs["allow_redirects"])
        self.assertGreater(kwargs["timeout"], 0)
        self.post.reset_mock()
        return kwargs

    def test_translation_uses_languages_and_transliteration_uses_scripts(self):
        for command, endpoint, fields, expected in (
            (TRANSLATE, "translate", {"inputLanguage": "Hindi", "outputLanguage": "Kannada"}, KANNADA_TRANSLATION),
            (TRANSLITERATE, "transliterate", {"inputScript": "Devanagari", "outputScript": "Kannada"},
             KANNADA_TRANSLITERATION),
        ):
            for key in KEYS:
                with self.subTest(endpoint=endpoint, length=len(key)):
                    self.post.return_value = SimpleNamespace(status_code=200, content=expected.encode())
                    self.assertEqual(self.run_example(command, " " + key + " "), (expected + "\n").encode())
                    kwargs = self.check_request(endpoint, key)
                    self.assertEqual(kwargs["json"], {"inputText": BATCH_HINDI[1], **fields})

    def test_ocr_multipart_and_output_modes(self):
        def upload(url, *, files, **kwargs):
            name, stream, mime = files["file"]
            self.assertEqual(stream.read(), b"mock PDF")
            self.assertTrue(name.endswith(".pdf"))
            self.assertNotIn("my scan", name)
            self.assertEqual(mime, "application/pdf")
            return SimpleNamespace(status_code=200, content=XML)

        self.post.side_effect = upload
        for args, key, expected in (([], KEYS[0], "Hello world\nನೀರು\n\nपानी\n".encode()),
                                    (["--xml"], KEYS[1], XML)):
            self.assertEqual(self.run_example([OCR, str(self.scan), *args], key), expected)
            kwargs = self.check_request("ocr", key)
            self.assertTrue(kwargs["files"]["file"][1].closed)

    def test_jpeg_and_invalid_xml(self):
        image = self.scan.with_suffix(".jpg")
        image.write_bytes(b"mock JPEG")
        self.post.return_value = SimpleNamespace(status_code=200, content=b"invalid")
        with self.assertRaisesRegex(SystemExit, "invalid OCR XML"):
            self.run_example([OCR, str(image)])
        kwargs = self.check_request("ocr", KEYS[0])
        self.assertEqual(kwargs["files"]["file"][2], "image/jpeg")

    def test_ocr_prints_text_and_saves_reusable_xml_in_one_request(self):
        samples = ROOT.parent / "samples"
        xml = (samples / "documents/scan.xml").read_bytes()
        output = self.xml.with_name("notice.xml")
        self.post.return_value = SimpleNamespace(status_code=200, content=xml)
        command = [OCR, str(samples / "images/notice.jpg"), "--save-xml", str(output)]
        self.assertIn(b"The library is open on Saturday.", self.run_example(command))
        self.check_request("ocr", KEYS[0])
        self.assertEqual(output.read_bytes(), xml)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_example(command)
        self.post.assert_not_called()
        self.assertEqual(output.read_bytes(), xml)
        self.post.return_value = SimpleNamespace(status_code=200, content=b"%PDF-1.7",
                                                 headers={"Content-Type": "application/pdf"})
        self.run_example([TEXT_PDF, str(output), "--output", str(self.output_pdf)])
        self.assertEqual(self.check_request("ocr/text-pdf", KEYS[0],
                                           **{"Content-Type": "application/xml; charset=utf-8"})["data"], xml)

    def test_direct_asr_skips_local_conversion_and_closes_audio(self):
        def upload(url, *, files, **kwargs):
            name, audio, mime = files["file"]
            self.assertEqual((name, mime), ("audio.wav", "audio/wav"))
            self.assertEqual(audio.read(4), b"RIFF")
            return Mock(status_code=200, json=Mock(return_value={"text": "hello"}))

        self.post.side_effect = upload
        command = ["stt/ASRClient.py", str(ROOT.parent / "samples/audio/hindi.wav"),
                   "--language", "Hindi", "--direct"]
        with patch.dict(sys.modules, {"soundfile": None, "librosa": None}), patch("subprocess.Popen") as ffmpeg:
            self.assertIn(b"hello", self.run_example(command))
            ffmpeg.assert_not_called()
        request = self.check_request("asr", KEYS[0])
        self.assertEqual(request["data"], {"language": "Hindi"})
        self.assertTrue(request["files"]["file"][1].closed)

    def test_direct_asr_missing_file_blocks_submission(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            self.run_example(["stt/ASRClient.py", str(self.output_pdf), "--direct"])
        self.post.assert_not_called()

    def test_hindi_mp3_walkthrough_uses_the_file_just_created(self):
        self.post.return_value = Mock(status_code=200, content=b"ID3sample",
                                      headers={"Content-Type": "audio/mpeg"})
        previous = Path.cwd()
        try:
            os.chdir(self.scan.parent)
            self.run_example(["tts/simple_tts.py"])
            self.check_request("synthesize", KEYS[0], **{"Content-Type": "application/json"})

            def upload(url, *, files, **kwargs):
                name, audio, mime = files["file"]
                self.assertEqual((name, mime, audio.read()), ("audio.mp3", "audio/mpeg", b"ID3sample"))
                return Mock(status_code=200, json=Mock(return_value={"text": "सौर मंडल"}))

            self.post.side_effect = upload
            transcript = self.run_example(["stt/ASRClient.py", "tts_output.mp3", "--language", "Hindi", "--direct"])
            self.assertIn("सौर मंडल".encode(), transcript)
            self.assertEqual(self.check_request("asr", KEYS[0])["data"], {"language": "Hindi"})
        finally:
            os.chdir(previous)

    def test_batch_translates_in_input_order_with_one_request(self):
        self.post.return_value.status_code = 200
        self.post.return_value.json.return_value = {"translatedSentences": BATCH_HINDI}
        for key in KEYS:
            self.assertEqual(self.run_example(BATCH, key), f"1. {BATCH_HINDI[0]}\n2. {BATCH_HINDI[1]}\n".encode())
            kwargs = self.check_request("translate/batch", key)
            self.assertEqual(kwargs["json"], [
                {"inputText": text, "inputLanguage": "English", "outputLanguage": "Hindi"}
                for text in BATCH_INPUT
            ])

    def test_partial_batch_keeps_original_positions_and_does_not_retry(self):
        self.post.return_value.status_code = 200
        self.post.return_value.json.return_value = {"translatedSentences": ["", BATCH_HINDI[1]]}
        with self.assertRaisesRegex(SystemExit, "item.*1"):
            self.run_example(BATCH)
        self.assertEqual(self.stdout.buffer.getvalue(), f"2. {BATCH_HINDI[1]}\n".encode())
        self.post.assert_called_once()

    def test_batch_rejects_invalid_responses(self):
        self.post.return_value.status_code = 200
        for value in ([], {}, {"translatedSentences": ["one"]}, {"translatedSentences": ["ok", None]}):
            self.post.return_value.json.return_value = value
            with self.assertRaisesRegex(SystemExit, "one translation per input"):
                self.run_example(BATCH)
        self.post.return_value.json.side_effect = ValueError()
        with self.assertRaisesRegex(SystemExit, "invalid JSON"):
            self.run_example(BATCH)

    def test_document_translation_uploads_file_and_languages_and_saves_bytes(self):
        for extension, mime in (
            (".PDF", "application/pdf"), (".doc", "application/msword"),
            (".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            (".html", "text/html"), (".htm", "text/html"),
        ):
            source = self.scan.with_suffix(extension)
            source.write_bytes(b"original")
            output = self.output_pdf.with_suffix(extension)

            def upload(url, *, files, **kwargs):
                name, stream, content_type = files["file"]
                self.assertEqual(stream.read(), b"original")
                self.assertTrue(name.endswith(extension.lower()))
                self.assertNotIn("my scan", name)
                self.assertEqual(content_type, mime)
                return SimpleNamespace(status_code=200, content=b"translated",
                                       headers={"Content-Type": mime + "; charset=UTF-8"})

            self.post.side_effect = upload
            command = [DOCUMENT, str(source), "--source", "Auto", "--target", "Hindi", "--output", str(output)]
            self.run_example(command)
            kwargs = self.check_request("translate/document", KEYS[0])
            self.assertEqual(kwargs["data"], {"inputLanguage": "Auto", "outputLanguage": "Hindi"})
            self.assertTrue(kwargs["files"]["file"][1].closed)
            self.assertEqual(output.read_bytes(), b"translated")
            self.assertEqual(source.read_bytes(), b"original")

    def test_text_pdf_reuses_saved_xml_without_ocr(self):
        pdf = b"%PDF-1.7\nmock\n%%EOF"
        self.post.return_value = SimpleNamespace(status_code=200, content=pdf,
                                                 headers={"Content-Type": "application/pdf"})
        self.run_example(self.pdf_command, KEYS[1])
        kwargs = self.check_request("ocr/text-pdf", KEYS[1], **{"Content-Type": "application/xml; charset=utf-8"})
        self.assertEqual(kwargs["data"], XML)
        self.assertNotIn("files", kwargs)
        self.assertEqual(self.output_pdf.read_bytes(), pdf)
        self.assertEqual(self.xml.read_bytes(), XML)

    def test_model_and_style_on_direct_and_translated_speech(self):
        for model, label in (("v2", "TTS v2"), ("v3", "TTS v3")):
            with self.subTest(model=model):
                # Inspect the basic client's request without writing its fixed output file.
                self.post.return_value = Mock(headers={})
                self.run_example(["tts/simple_tts.py", "--text", BATCH_HINDI[1], "--voice", "hi-m3",
                                  "--model", model, "--style", "Conversational"])
                request = self.check_request("synthesize", KEYS[0], **{"Content-Type": "application/json"})
                self.assertEqual(json.loads(request["data"]), {
                    "text": BATCH_HINDI[1], "language": "Hindi", "voiceName": "hi-m3",
                    "ttsModelType": label, "voiceStyle": "Conversational",
                })
                self.post.return_value = SimpleNamespace(status_code=200, content=b"ID3audio",
                                                         headers={"Content-Type": "audio/mpeg"})
                self.run_example(self.speech_command + ["--model", model, "--voice", "en-kn-f1", "--style", "Book"])
                self.assertEqual(self.check_request("synthesize", KEYS[0])["json"], {
                    "text": KANNADA_TRANSLATION, "language": "Kannada", "translateToLanguage": "English",
                    "voiceName": "en-kn-f1", "ttsModelType": label, "voiceStyle": "Book",
                })
                self.assertEqual(self.mp3.read_bytes(), b"ID3audio")
                self.mp3.unlink()

    def test_invalid_model_or_v1_voice_stops_before_rest_request(self):
        for command in (["tts/simple_tts.py"], self.speech_command):
            for args in (["--model", "v4", "--voice", "kn-f1"], ["--model", "v2"],
                         ["--model", "v3", "--voice", "Female2"], ["--style", " "]):
                with self.subTest(script=command[0], args=args), redirect_stderr(io.StringIO()), \
                        self.assertRaises(SystemExit) as error:
                    self.run_example(command + args)
                self.assertEqual(error.exception.code, 2)
        self.post.assert_not_called()

    def test_translate_and_synthesize_is_one_request_and_saves_audio(self):
        self.post.return_value = SimpleNamespace(status_code=200, content=b"ID3audio",
                                                 headers={"Content-Type": "audio/mpeg"})
        for key, voice in zip(KEYS, ("Female1", "Male1")):
            args = [] if voice == "Female1" else ["--voice", voice]
            self.run_example(self.speech_command + args, key)
            request = self.check_request("synthesize", key)
            self.assertEqual(request["json"], {"text": KANNADA_TRANSLATION, "language": "Kannada",
                                               "translateToLanguage": "English", "voiceName": voice})
            self.assertEqual(self.mp3.read_bytes(), b"ID3audio")
            self.mp3.unlink()

    def test_translate_and_synthesize_checks_input_before_sending(self):
        for args in (["--source", "English"], ["--target", "Auto"], ["--text", " "],
                     ["--voice", " "], ["--output", "wrong.wav"]):
            with self.assertRaises(SystemExit):
                self.run_example(self.speech_command + args)
        self.mp3.write_bytes(b"keep")
        with self.assertRaisesRegex(SystemExit, "new .mp3"):
            self.run_example(self.speech_command)
        self.assertEqual(self.mp3.read_bytes(), b"keep")
        self.post.assert_not_called()

    def test_translate_and_synthesize_rejects_invalid_audio(self):
        for mime, data in (("text/html", b"error"), ("audio/mpeg", b"")):
            self.post.return_value = SimpleNamespace(status_code=200, content=data, headers={"Content-Type": mime})
            with self.assertRaisesRegex(SystemExit, "Expected MP3"):
                self.run_example(self.speech_command)
            self.assertFalse(self.mp3.exists())

    def test_local_errors_prevent_billable_requests(self):
        for xml in (b"plain text", b"<document/>", b"<other><page/></other>"):
            self.xml.write_bytes(xml)
            with self.assertRaisesRegex(SystemExit, "OCR"):
                self.run_example(self.pdf_command)
        for command in (
            BATCH + ["--text", " "], BATCH + ["--target", "Auto"],
            self.document_command + ["--target", "Auto"],
            self.document_command[:-1] + ["wrong.docx"], self.pdf_command[:-1] + ["wrong.txt"],
            [DOCUMENT, "scan.jpg", *self.document_command[2:]],
        ):
            with self.assertRaises(SystemExit):
                self.run_example(command)
        self.post.assert_not_called()

    def test_existing_outputs_are_not_replaced_or_billed_again(self):
        self.output_pdf.write_bytes(b"keep")
        for command in (self.document_command, self.pdf_command):
            with self.assertRaisesRegex(SystemExit, "new output"):
                self.run_example(command)
            self.assertEqual(self.output_pdf.read_bytes(), b"keep")
        self.post.assert_not_called()

    def test_unexpected_response_does_not_create_a_file(self):
        for command, mime, data in (
            (self.document_command, "text/html", b"error"),
            (self.document_command, "application/pdf", b""),
            (self.pdf_command, "application/pdf", b"error"),
            (self.pdf_command, "text/plain", b"%PDF-"),
        ):
            self.post.return_value = SimpleNamespace(status_code=200, content=data, headers={"Content-Type": mime})
            with self.assertRaisesRegex(SystemExit, "Expected"):
                self.run_example(command)
            self.assertFalse(self.output_pdf.exists())

    def test_missing_key_rejected_before_upload_or_network(self):
        for command in (TRANSLATE, TRANSLITERATE, [OCR, "missing.pdf"], BATCH,
                        self.document_command, self.pdf_command, self.speech_command):
            for key in (None, "", "   "):
                with self.assertRaisesRegex(SystemExit, "BHASHINI_API_KEY"):
                    self.run_example(command, key)
        self.post.assert_not_called()

    def test_invalid_inputs_stay_local(self):
        for command in (TRANSLATE, TRANSLITERATE):
            with self.assertRaisesRegex(SystemExit, "blank"):
                self.run_example([*command, "--text", " "])
        with self.assertRaisesRegex(SystemExit, "PDF or JPEG"):
            self.run_example([OCR, "file.txt"])
        with self.assertRaisesRegex(SystemExit, "Cannot read"):
            self.run_example([OCR, "missing.pdf"])
        self.post.assert_not_called()

    def test_failures_are_not_retried_or_echoed(self):
        for command in (TRANSLATE, TRANSLITERATE, [OCR, str(self.scan)], BATCH,
                        self.document_command, self.pdf_command, self.speech_command):
            for status in (302, 401, 503):
                self.post.return_value = SimpleNamespace(status_code=status, content=KEYS[0].encode())
                with self.assertRaisesRegex(SystemExit, f"HTTP {status}") as error:
                    self.run_example(command)
                self.assertNotIn(KEYS[0], str(error.exception))
                self.assertFalse(self.output_pdf.exists())
                self.assertFalse(self.mp3.exists())
                self.post.assert_called_once()
                self.post.reset_mock()
