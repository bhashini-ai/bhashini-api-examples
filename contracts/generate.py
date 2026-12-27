"""Build the portable API skill's public contracts. No network or third-party packages."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".agents/skills/bhashini-api/contracts"
API = json.loads((ROOT / "contracts/public-api.json").read_bytes())
ENUMS = API["enums"]
JSON = "application/json"
BINARY = {"type": "string", "format": "binary"}
STRING = {"type": "string"}
TEXT = {"type": "string", "minLength": 1, "pattern": r"\S"}


def ref(name):
    return {"$ref": "#/components/schemas/" + name}


def choice(values):
    return {"type": "string", "enum": list(values)}


def obj(properties, required=(), *, closed=True):
    schema = {"type": "object", "properties": properties, "additionalProperties": not closed}
    if required:
        schema["required"] = list(required)
    return schema


def dto(name, required, **overrides):
    fields = API["fields"][name]
    if not set(overrides) | set(required) <= fields.keys():
        raise ValueError("Unknown field in " + name)
    types = {"String": TEXT, "int": {"type": "integer"}, "long": {"type": "integer"},
             "Long": {"type": "integer"}, "Float": {"type": "number"}, "float": {"type": "number"},
             "Boolean": {"type": "boolean"}, "boolean": {"type": "boolean"}}
    return obj({k: overrides.get(k, types.get(t, ref(t))) for k, t in fields.items()}, required)


def catalogs():
    # The public guide lists styles by voice group; backend reference files are deployment-specific.
    guide = (ROOT / "REFERENCE.md").read_text(encoding="utf-8")
    table = guide.split("### TTS v2 and v3 voices")[1].split("### TTS v1 voices")[0]
    tokens = lambda cell: re.findall(r"`([\w-]+)`", cell)
    styles = tokens(table.split("**All 11**")[1].split(".")[0])
    if set(styles) != set(ENUMS["VoiceStyle"]) - {"Custom"}:
        raise ValueError("Review the public voice styles")
    voices = {}
    for group, ids, cell in re.findall(r"^\| ([\w-]+) \| (`[^|]+) \| ([^|]+) \|$", table, re.M):
        supported = styles if cell == "All 11" else tokens(cell)
        for voice in tokens(ids):
            if voice in voices or not supported or not set(supported) <= set(styles):
                raise ValueError("Review voice " + voice)
            voices[voice] = {"nativeLanguage": group.split("-")[0], "styles": supported}
    return {"languageScripts": API["languages"], "scripts": ENUMS["Script"], "autoDetect": "Auto"}, {
        "v1": {"model": "TTS v1", "styles": ["Neutral"], "byLanguage": API["v1Voices"]},
        "catalog": {"models": ["TTS v2", "TTS v3"], "voices": voices}}


def common():
    return {
        "Language": choice(API["languages"]),
        "SourceLanguage": choice([*API["languages"], "Auto"]),
        "AsrModelType": {**choice(ENUMS["AsrModelType"]), "default": "v1"},
        "AsrTranscriptionMode": {**choice(ENUMS["AsrTranscriptionMode"]), "default": "Native"},
        "TtsModelType": choice(ENUMS["TtsModelType"]),
        "VoiceStyle": {**choice(s for s in ENUMS["VoiceStyle"] if s != "Custom"), "default": "Neutral"},
        "TextToSpeechInput": dto("TextToSpeechInput", ["text", "language", "voiceName"],
                                 speechRate={"type": "number", "minimum": 0, "exclusiveMinimum": True},
                                 generatedAudioDuration={"type": "number", "description": "Desired duration in seconds."}),
    }


def sample(task):
    return json.loads((ROOT / "samples/requests" / (task + ".json")).read_bytes())


def rest():
    schemas = common()
    schemas.update({
        "Script": choice(ENUMS["Script"]),
        "TranslateInput": dto("TranslateInput", ["inputText", "inputLanguage", "outputLanguage"],
                              inputLanguage=ref("SourceLanguage")),
        "NormalizeInput": dto("NormalizeInput", ["text", "language"]),
        "TransliterateInput": {**dto("TransliterateInput", ["inputText", "outputScript"]),
                               "anyOf": [{"required": ["inputScript"]}, {"required": ["inputLanguage"]}]},
        "TranslateResponse": obj({
            "translatedSentences": {"type": "array", "items": STRING,
                                    "description": "In input order. An empty entry can indicate a failed item."},
            "detectedInputLanguages": {"type": "array", "items": {"type": "string", "nullable": True}},
        }, ["translatedSentences"], closed=False),
        "Transcript": obj({"text": STRING, "language": ref("SourceLanguage"), "languageConfidence": {"type": "number"},
                           "model": ref("AsrModelType"), "transcriptionMode": ref("AsrTranscriptionMode")},
                          ["text"], closed=False),
    })
    bodies = {name: ref(name) for name in ("TranslateInput", "NormalizeInput", "TransliterateInput", "TextToSpeechInput")}
    bodies["TranslateInput[]"] = {"type": "array", "minItems": 1, "items": ref("TranslateInput")}
    bodies["String"] = TEXT
    tasks = {"translate": "translate", "synthesize": "tts", "transliterate": "transliterate",
             "translate/batch": "batch"}
    summaries = {
        "translate": "Translate text", "translate/batch": "Translate an ordered array of texts",
        "translate/document": "Translate an HTML, DOC, DOCX or PDF file", "transliterate": "Change writing system",
        "synthesize": "Speak text, optionally translating it first", "normalize": "Expand numbers and abbreviations",
        "ocr": "Read a scanned image or PDF", "ocr/text-pdf": "Convert saved OCR XML into a searchable PDF",
        "asr": "Transcribe uploaded audio",
    }
    paths = {}
    for path, route in API["rest"].items():
        slug = path[len("/v1/"):]
        if route["form"]:
            form_types = {"language": "SourceLanguage", "inputLanguage": "SourceLanguage"}
            fields = {k: BINARY if t == "EntityPart" else ref(form_types.get(k, t))
                      for k, t in route["form"].items()}
            body = obj(fields, list(fields))
        else:
            body = bodies[route["body"]]
        request = {mime: {"schema": body} for mime in route["consumes"]}
        if slug in tasks:
            request[JSON]["example"] = sample(tasks[slug])
        elif slug == "normalize":
            request[JSON]["example"] = {"language": "English", "text": "The trip took 12 hours."}
        output = {mime: {"schema": STRING if mime in ("text/plain", "application/xml") else BINARY}
                  for mime in route["produces"]}
        if JSON in output:
            output[JSON]["schema"] = ref("Transcript" if slug == "asr" else "TranslateResponse")
        if slug == "translate/document":
            for mime in ("text/html", "application/pdf", "application/msword",
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document"):
                output[mime] = {"schema": BINARY}
        responses = {"200": {"description": "Success", "content": output},
                     "400": {"description": "Invalid request"}, "401": {"description": "Authentication failed"},
                     "default": {"description": "Unexpected failure; do not assume a JSON response or replay automatically."}}
        operation = {"summary": summaries[slug], "operationId": slug.replace("/", "_").replace("-", "_"),
                     "requestBody": {"required": True, "content": request}, "responses": responses}
        if route["idempotencyKey"]:
            operation["parameters"] = [{"name": "Idempotency-Key", "in": "header", "schema": TEXT,
                                        "description": "Unique billing operation key. Not a response replay guarantee."}]
            responses.update({"402": {"description": "Billing rejected"}, "403": {"description": "Forbidden"},
                              "503": {"description": "Temporarily unavailable"}})
        paths[path] = {"post": operation}
    return {"openapi": "3.0.3", "info": {"title": "Bhashini.ai public REST API", "version": "1.0.0"},
            "servers": [{"url": "https://tts.bhashini.ai"}], "security": [{"ApiKey": []}],
            "paths": paths, "components": {"schemas": schemas, "securitySchemes": {
                "ApiKey": {"type": "apiKey", "in": "header", "name": "X-API-KEY"}}}}


def streams():
    # AsyncAPI operations use the integrating client's perspective.
    schemas = common()
    schemas["TextToSpeechInput"]["properties"]["speechRate"] = {"type": "number", "exclusiveMinimum": 0}
    pcm = {"encoding": "linear16", "samplingRate": 16000, "bitsPerSample": 16,
           "numChannels": 1, "isSigned": True, "isBigEndian": False}
    schemas["EncodingConfig"] = dto("EncodingConfig", [], **{k: {"const": v} for k, v in pcm.items()})
    schemas["SpeechSegmentationConfig"] = dto("SpeechSegmentationConfig", [])
    channels, operations = {}, {}

    def control(*events):
        return obj({"event": choice(events)}, ["event"])

    def msg(schema, example=None):
        result = {"contentType": JSON, "payload": schema}
        if example:
            result["examples"] = [{"payload": example}]
        return result

    def audio(description):
        return {"contentType": "application/octet-stream", "description": description, "payload": BINARY}

    def channel(name, send, receive):
        channels[name] = {"address": API["streams"][name], "messages": {**send, **receive}}
        for action, messages in (("send", send), ("receive", receive)):
            prefix = "#/channels/" + name
            operations[action + name.upper()] = {
                "action": action, "channel": {"$ref": prefix},
                "messages": [{"$ref": prefix + "/messages/" + key} for key in messages]}

    channel("tts", {
        "synthesize": msg(dto("TtsWebSocketMessage", ["event", "ttsInput"], event=choice(["Synthesize"])),
                          {"event": "Synthesize", "ttsInput": sample("tts")}),
        "stop": msg(control("Stop", "End")),
    }, {
        "audio": audio("Binary audio messages in the requested encoding, in playback order."),
        "done": msg(control("done")),
        "failure": msg(obj({"event": choice(["error"]), "error": STRING, "message": STRING},
                           ["event", "error"], closed=False)),
    })
    channels["tts"]["bindings"] = {"ws": {"method": "GET", "query": obj({
        "encoding": {**choice(ENUMS["TtsChunkEncoding"]), "default": "MP3"}, "speechRate": {"type": "number"}})}}
    channel("stt", {
        "start": msg(dto("SttWebSocketConfig", ["event", "language"], language=ref("SourceLanguage"),
                         event=choice(["start"])),
                     {"event": "start", "language": "Kannada", "inputEncoding": pcm, "useVad": False,
                      "translateToLanguage": "English"}),
        "audio": audio("Raw signed 16-bit little-endian mono PCM at 16000 Hz, without a WAV header."),
        "control": msg(control("finalize", "stop")),
    }, {
        "transcript": msg(obj({"transcript": STRING, "isFinal": {"type": "boolean"},
                               "translatedTranscript": STRING, "transliteratedTranscript": STRING,
                               "language": ref("SourceLanguage"), "languageConfidence": {"type": "number"},
                               "model": ref("AsrModelType"), "transcriptionMode": ref("AsrTranscriptionMode")},
                              ["transcript", "isFinal"], closed=False)),
        "speech": msg(control("speech_start", "speech_pause", "speech_resume", "speech_end", "inactivity_timeout")),
        "detected": msg(obj({"event": choice(["language_detected"]), "language": ref("Language"),
                             "languageConfidence": {"type": "number"}}, ["event", "language"], closed=False)),
        "undetected": msg(obj({"event": choice(["language_detection_failed"]), "message": STRING,
                               "isFinal": {"type": "boolean"}}, ["event"], closed=False)),
        "failure": msg(obj({"error": STRING}, ["error"], closed=False)),
    })
    return {"asyncapi": "3.0.0", "info": {"title": "Bhashini.ai speech streams", "version": "1.0.0",
            "description": "Client perspective. Use exactly one apikey.<raw key> WebSocket subprotocol. "
                           "This profile describes the 16 kHz PCM input used by the examples."},
            "servers": {"production": {"host": "tts.bhashini.ai", "protocol": "wss",
                                      "security": [{"$ref": "#/components/securitySchemes/ApiKey"}]}},
            "channels": channels, "operations": operations,
            "components": {"schemas": schemas, "securitySchemes": {"ApiKey": {
                "type": "httpApiKey", "in": "header", "name": "Sec-WebSocket-Protocol",
                "description": "Offer apikey.<raw key> as a subprotocol, not a URL parameter."}}}}


def build():
    languages, voices = catalogs()
    return {"languages.json": languages, "voices.json": voices, "openapi.json": rest(), "asyncapi.json": streams()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate the checked-in contracts")
    args = parser.parse_args()
    if args.write:
        DEST.mkdir(parents=True, exist_ok=True)
    for filename, data in build().items():
        path = DEST / filename
        content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if args.write:
            path.write_text(content, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Stale {filename}: review changes and run python3 contracts/generate.py --write")
