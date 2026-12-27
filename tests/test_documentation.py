"""Validate local documentation without running shell examples or calling a service."""

import argparse
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
import wave
from xml.etree import ElementTree as ET
import zipfile

from contracts import BATCH_HINDI, BATCH_INPUT, KANNADA_TRANSLATION, KANNADA_TRANSLITERATION, QUICKSTART_HINDI


ROOT = Path(__file__).resolve().parents[1]
GUIDES = [ROOT / "README.md", ROOT / "REFERENCE.md", *sorted(ROOT.glob("*/README.md")),
          *sorted(ROOT.glob("python/*/README.md"))]


def shell_blocks():
    for path in GUIDES:
        for block in re.findall(r"^```(?:sh|bash)\n(.*?)^```", path.read_text(encoding="utf-8"), re.M | re.S):
            yield path.relative_to(ROOT), block


class Parsed(Exception):
    """Stop at the CLI boundary, before opening input files, sockets or a microphone."""


original_parse = argparse.ArgumentParser.parse_known_args


def check_arguments(parser, *args, **kwargs):
    # argparse.parse_args also uses parse_known_args. Reject leftovers in either case.
    _, unknown = original_parse(parser, *args, **kwargs)
    if unknown:
        raise AssertionError(f"Unknown options: {unknown}")
    raise Parsed


class DocumentationTests(unittest.TestCase):
    def test_reference_language_and_script_names(self):
        reference = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `(\w+)` \| `(\w+)` \|$", reference, re.M)
        languages = set("Assamese Bengali Bodo Dogri English Gujarati Hindi Kannada Kashmiri Konkani "
                        "Maithili Malayalam Manipuri Marathi Nepali Odia Punjabi Sanskrit Santali "
                        "Sindhi Tamil Telugu Urdu".split())
        self.assertCountEqual([name for name, _ in rows], languages)
        scripts = dict(rows)
        self.assertEqual(scripts["Punjabi"], "Gurmukhi")
        self.assertEqual(scripts["Santali"], "OlChiki")
        self.assertEqual(scripts["Manipuri"], "Meitei")
        for variant in ("Kashmiri_Arabic", "Manipuri_Bengali", "Sindhi_Arabic"):
            self.assertIn(f"`{variant}`", reference)

    def test_reference_voice_styles_and_synthesis_examples(self):
        reference = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
        catalog = reference.split("### TTS v2 and v3 voices")[1].split("\n### ", 1)[0]
        all_styles = set(re.findall(r"`(\w+)`", catalog.split("**All 11**")[1].split(".")[0]))
        self.assertEqual(all_styles, {"Neutral", "News", "Conversational", "Book", "Command",
                                      "Happy", "Sad", "Fear", "Disgust", "Anger", "Surprise"})
        voices = {}
        for ids, cell in re.findall(r"^\| [^|]+ \| (`[^|]+) \| ([^|]+) \|$", catalog, re.M):
            styles = all_styles if cell == "All 11" else set(re.findall(r"`(\w+)`", cell))
            self.assertTrue(styles and styles <= all_styles, cell)
            for voice in re.findall(r"`([\w-]+)`", ids):
                self.assertNotIn(voice, voices)
                voices[voice] = styles
        self.assertEqual(len(voices), 51)
        self.assertEqual(sum(len(styles) for styles in voices.values()), 196)
        self.assertEqual(voices["hi-m3"], {"Conversational"})
        self.assertEqual(voices["kn-f1"], all_styles)
        for _, block in shell_blocks():
            for line in block.replace("\\\n", " ").splitlines():
                if not line.startswith("python python/tts/"):
                    continue
                args = shlex.split(line)
                if "--model" in args:
                    self.assertIn("--voice", args, line)
                if "--voice" not in args:
                    continue
                voice = args[args.index("--voice") + 1]
                style = args[args.index("--style") + 1] if "--style" in args else "Neutral"
                if "--model" in args or "-" in voice:
                    self.assertIn(voice, voices, line)
                    self.assertIn(style, voices[voice], line)

    def test_local_links_and_heading_anchors(self):
        for guide in GUIDES:
            text = guide.read_text(encoding="utf-8")
            self.assertEqual(text.count("```") % 2, 0, guide)
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if link.startswith(("https://", "http://")):
                    continue
                name, _, anchor = link.partition("#")
                target = guide.parent / name if name else guide
                with self.subTest(guide=guide, link=link):
                    self.assertTrue(target.exists(), target)
                    if anchor:
                        headings = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.M)
                        slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                        self.assertIn(anchor, slugs)

    def test_key_prompt_is_masked_and_portable(self):
        prompts = [block for _, block in shell_blocks() if "read " in block]
        self.assertEqual(len(prompts), 1)
        lines = prompts[0].splitlines()
        # Bash's read -p looks for a coprocess in zsh. Never execute arbitrary README text.
        self.assertEqual(lines[0], "export BHASHINI_API_KEY")
        self.assertEqual(lines[-1], "read -rs BHASHINI_API_KEY")
        self.assertNotIn("$BHASHINI_API_KEY", prompts[0])
        self.assertIn('Read-Host "Bhashini.ai API key" -MaskInput',
                      (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_first_translation_matches_shared_request(self):
        request = json.loads((ROOT / "samples/requests/translate.json").read_bytes())
        readme = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("> " + request["inputText"], readme)
        self.assertIn("> " + QUICKSTART_HINDI, readme)
        commands = [shlex.split(line) for path, block in shell_blocks() if path == Path("python/README.md")
                    for line in block.splitlines() if line.startswith("python python/translation/translate.py ")]
        self.assertEqual(commands, [["python", "python/translation/translate.py", "--text", request["inputText"],
                                     "--source", request["inputLanguage"], "--target", request["outputLanguage"]]])

    def test_sentence_examples_match_documented_requests_and_results(self):
        translation = (ROOT / "python/translation/README.md").read_text(encoding="utf-8")
        transliteration = (ROOT / "python/transliteration/README.md").read_text(encoding="utf-8")
        reference = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
        commands = [shlex.split(line) for _, block in shell_blocks()
                    for line in block.splitlines() if line.startswith("python python/")]
        self.assertIn(["python", "python/translation/translate_batch.py", "--source", "English", "--target", "Hindi",
                       "--text", BATCH_INPUT[0], "--text", BATCH_INPUT[1]], commands)
        self.assertIn(["python", "python/transliteration/transliterate.py", "--text", BATCH_HINDI[1],
                       "--source", "Devanagari", "--target", "Kannada"], commands)
        self.assertIn(["python", "python/translation/translate.py", "--text", BATCH_HINDI[1],
                       "--source", "Hindi", "--target", "Kannada"], commands)
        self.assertIn(f"1. {BATCH_HINDI[0]}\n2. {BATCH_HINDI[1]}", translation)
        for english, hindi in zip(BATCH_INPUT, BATCH_HINDI):
            self.assertIn(f"| {english} | {hindi} |", reference)
        for guide in (reference, transliteration):
            self.assertIn(KANNADA_TRANSLITERATION, guide)
            self.assertIn(KANNADA_TRANSLATION, guide)

    def test_speech_examples_use_the_same_sentence_across_languages(self):
        reference = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
        self.assertIn("> " + KANNADA_TRANSLATION, reference.splitlines())
        sentences = {"English": BATCH_INPUT[1], "Hindi": BATCH_HINDI[1], "Kannada": KANNADA_TRANSLATION}
        examples = set()
        for _, block in shell_blocks():
            for line in block.splitlines():
                if not line.startswith("python python/tts/") or "--text" not in line:
                    continue
                args = shlex.split(line)
                flag = next(option for option in ("--language", "--lang", "--source") if option in args)
                language = args[args.index(flag) + 1]
                self.assertEqual(args[args.index("--text") + 1], sentences[language], line)
                examples.add((Path(args[1]).stem, language))
        self.assertTrue({("simple_tts", "Kannada"), ("translate_and_synthesize", "Kannada"),
                         ("websocket_tts", "Kannada"), ("websocket_tts", "Hindi"),
                         ("websocket_tts", "English")} <= examples)

    def test_shell_syntax_and_curl_contract(self):
        curl_count = 0
        for name, block in shell_blocks():
            for shell in ("bash", "zsh"):
                if shutil.which(shell):
                    result = subprocess.run([shell, "-n"], input=block, text=True, capture_output=True)
                    self.assertEqual(result.returncode, 0, (name, result.stderr))
            if "| curl " in block:
                curl_count += 1
                args = shlex.split(block.replace("\\\n", " "))
                self.assertIn("X-API-KEY: %s\\n", args)
                self.assertIn("@-", args)
                self.assertEqual(args[-1], "https://tts.bhashini.ai/v1/translate")
                self.assertEqual(json.loads(args[args.index("--data") + 1]),
                                 json.loads((ROOT / "samples/requests/translate.json").read_bytes()))
        self.assertEqual(curl_count, 1)

    def test_documented_commands_match_real_parsers_and_files(self):
        modules = {name: Mock() for name in ("requests", "httpx", "soundfile", "librosa",
                                              "websockets", "websockets.exceptions", "pyaudio")}
        seen = set()
        for name, block in shell_blocks():
            for line in block.replace("\\\n", " ").splitlines():
                args = shlex.split(line)
                for arg in args:
                    if arg.startswith(("samples/", "python/", "tests/")):
                        self.assertTrue((ROOT / arg).is_file(), (name, arg))
                if len(args) < 2 or args[0] not in ("python", "python3") or not args[1].endswith(".py"):
                    continue
                script = (ROOT / args[1]).resolve()
                self.assertIn(ROOT / "python", script.parents)
                seen.add(script)
                errors = io.StringIO()
                with self.subTest(command=line), patch.dict(sys.modules, modules), \
                        patch.object(sys, "argv", args[1:]), redirect_stderr(errors), \
                        patch.object(argparse.ArgumentParser, "parse_known_args", check_arguments):
                    with self.assertRaises(Parsed):
                        runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(seen, set(ROOT.glob("python/*/*.py")))

    def test_bundled_recordings_match_original_pcm_and_documented_durations(self):
        guide = (ROOT / "samples/README.md").read_text(encoding="utf-8")
        # Frame counts capture the full duration without rounding to display precision.
        for language, rate, frames in (
            ("kannada", 48000, 430779),
            ("hindi", 48000, 402591),
            ("telugu", 16000, 368960),
        ):
            path = ROOT / "samples/audio" / (language + ".wav")
            with self.subTest(language=language), wave.open(str(path), "rb") as recording:
                self.assertEqual(recording.getparams()[:4], (1, 2, rate, frames))
                samples = recording.readframes(frames)
                self.assertEqual(len(samples), 2 * frames)
                self.assertTrue(any(samples))
                self.assertIn(f"(audio/{path.name}) | {rate // 1000} kHz | {frames / rate:.2f} s |", guide)

    def test_notice_and_ocr_inputs(self):
        documents = ROOT / "samples/documents"
        self.assertIn("Saturday", (documents / "notice.html").read_text(encoding="utf-8"))
        with zipfile.ZipFile(documents / "notice.docx") as doc:
            self.assertIsNone(doc.testzip())
            self.assertIn(b"Saturday", doc.read("word/document.xml"))
        self.assertTrue((documents / "notice.pdf").read_bytes().startswith(b"%PDF-"))
        self.assertTrue((ROOT / "samples/images/notice.jpg").read_bytes().startswith(b"\xff\xd8"))
        root = ET.parse(documents / "scan.xml").getroot()
        self.assertEqual(root.tag, "{http://mile.ee.iisc.ernet.in/schemas/ocr_output}document")
        words = root.findall("{*}page/{*}block/{*}line/{*}word")
        self.assertIn("Saturday.", [word.attrib["unicode"] for word in words])
        for word in words:
            for axis in ("row", "col"):
                self.assertLess(int(word.attrib[axis + "Start"]), int(word.attrib[axis + "End"]))
