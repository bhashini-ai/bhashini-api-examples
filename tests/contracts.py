"""Expected public request paths and bundled sample inputs."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
QUICKSTART_HINDI = "चंद्रयान-3 चंद्रयान कार्यक्रम में तीसरा मिशन है, जो इसरो द्वारा विकसित चंद्र-अन्वेषण मिशनों की एक श्रृंखला है।"
BATCH_INPUT = [
    "We watched the launch of Chandrayaan-3 at school.",
    "We saw the Moon through a telescope.",
]
BATCH_HINDI = [
    "हमने स्कूल में चंद्रयान-3 का प्रक्षेपण देखा।",
    "हमने दूरबीन से चाँद देखा।",
]
KANNADA_TRANSLITERATION = "ಹಮನೇ ದೂರಬೀನ ಸೇ ಚಾಁದ ದೇಖಾ।"
KANNADA_TRANSLATION = "ನಾವು ದೂರದರ್ಶಕದ ಮೂಲಕ ಚಂದ್ರನನ್ನು ನೋಡಿದೆವು."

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
