"""Check a public request body locally. Never reads credentials, audio or upload paths."""
import argparse
import json
import math
from pathlib import Path
import sys

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts"


def load(name):
    return json.loads((CONTRACTS / (name + ".json")).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(value, schema, schemas, path="body"):
    """Evaluate only the request constraints used in the bundled profile."""
    if "$ref" in schema:
        schema = schemas[schema["$ref"].split("/")[-1]]
    if "const" in schema:
        expected = schema["const"]
        require(type(value) is type(expected) and value == expected, path + ": use the documented PCM settings")
        return
    kind = schema["type"]
    if kind == "object":
        require(isinstance(value, dict), path + ": expected an object")
        fields = schema["properties"]
        require(value.keys() <= fields.keys(), path + ": unexpected field; check spelling and nesting")
        for key in schema.get("required", []):
            require(key in value, path + ": missing " + key)
        if "anyOf" in schema:
            require(any(set(option["required"]) <= value.keys() for option in schema["anyOf"]),
                    path + ": provide inputScript or inputLanguage")
        for key, item in value.items():
            check(item, fields[key], schemas, path + "." + key)
    elif kind == "array":
        require(isinstance(value, list) and len(value) >= schema.get("minItems", 0), path + ": expected a nonempty array")
        for index, item in enumerate(value):
            check(item, schema["items"], schemas, f"{path}[{index}]")
    elif kind == "string":
        require(isinstance(value, str) and value.strip(), path + ": expected nonblank text")
        if "enum" in schema:
            require(value in schema["enum"], path + ": unknown value; check spelling and case")
    elif kind == "boolean":
        require(type(value) is bool, path + ": expected a boolean")
    elif kind in ("integer", "number"):
        require(type(value) is int or (kind == "number" and type(value) is float and math.isfinite(value)),
                path + ": invalid number")
        if "exclusiveMinimum" in schema:
            bound = schema["exclusiveMinimum"]
            require(value > (schema["minimum"] if bound is True else bound), path + ": must be positive")
    else:
        raise ValueError("Unsupported schema")


def check_voice(body):
    voices = load("voices")
    name = body["voiceName"]
    style = body.get("voiceStyle", "Neutral")
    model = body.get("ttsModelType")
    catalog = voices["catalog"]
    if name in catalog["voices"]:
        require(model is None or model in catalog["models"], "Catalog voices require TTS v2 or TTS v3")
        require(style in catalog["voices"][name]["styles"], "Unsupported style for this voice; check voices.json")
    else:
        v1 = voices["v1"]
        require(model in (None, v1["model"]) and style in v1["styles"], "Check the voice, model and style")
        for language in (body["language"], body.get("translateToLanguage", body["language"])):
            require(name in v1["byLanguage"].get(language, []), "Unknown voice for this language; check voices.json")


def validate(path, body):
    if path.startswith("/v1/"):
        spec = load("openapi")
        require(path in spec["paths"], "Unknown public REST path")
        content = spec["paths"][path]["post"]["requestBody"]["content"]
        check(body, next(iter(content.values()))["schema"], spec["components"]["schemas"])
        if path == "/v1/synthesize":
            check_voice(body)
        return
    spec = load("asyncapi")
    require(isinstance(body, dict) and isinstance(body.get("event"), str), "Expected a WebSocket event")
    for name, channel in spec["channels"].items():
        if path != channel["address"]:
            continue
        operation = spec["operations"]["send" + name.upper()]
        for entry in operation["messages"]:
            message = channel["messages"][entry["$ref"].split("/")[-1]]
            if message["contentType"] != "application/json":
                continue
            schema = message["payload"]
            if body["event"] in schema["properties"]["event"]["enum"]:
                check(body, schema, spec["components"]["schemas"])
                if "ttsInput" in body:
                    check_voice(body["ttsInput"])
                return
    raise ValueError("Unknown WebSocket path or client event; check case and omit the query string")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Operation path, e.g. /v1/translate or /stream/tts")
    parser.add_argument("file", help="JSON, multipart field manifest or raw OCR XML; use - for stdin")
    args = parser.parse_args()
    try:
        data = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        text = data.decode("utf-8")
        body = text if args.path == "/v1/ocr/text-pdf" else json.loads(text, object_pairs_hook=unique)
        validate(args.path, body)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        parser.exit(1, "Cannot read the expected UTF-8 request. Check the file and syntax.\n")
    except ValueError as error:
        parser.exit(1, f"Invalid request: {error}\n")
    print("Request shape matches the bundled profile. No API call made.")


if __name__ == "__main__":
    main()
