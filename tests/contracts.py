"""Expected public request paths and bundled sample inputs."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
PATHS = {
    "translate": "translate", "batch": "translate/batch", "document": "translate/document",
    "transliterate": "transliterate", "tts": "synthesize", "translate-speak": "synthesize",
    "asr": "asr", "ocr": "ocr", "pdf": "ocr/text-pdf",
}
UPLOADS = {
    "document": ("documents/notice.html", "text/html", {"inputLanguage": "English", "outputLanguage": "Hindi"}),
    "asr": ("audio/telugu.wav", "audio/wav", {"language": "Telugu"}),
    "ocr": ("images/notice.jpg", "image/jpeg", {}),
}
