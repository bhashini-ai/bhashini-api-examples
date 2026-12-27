import json
import unittest

from contracts import BATCH_HINDI, BATCH_INPUT, KANNADA_TRANSLATION, ROOT, PATHS, SAMPLES, UPLOADS


class RequestTests(unittest.TestCase):
    def test_json_samples(self):
        samples = {file.stem: json.loads(file.read_bytes()) for file in (SAMPLES / "requests").glob("*.json")}
        self.assertEqual(samples["translate"], {
            "inputText": "Chandrayaan-3 is the third mission in the Chandrayaan programme, a series of lunar-exploration missions developed by ISRO.",
            "inputLanguage": "English", "outputLanguage": "Hindi",
        })
        self.assertEqual(samples["batch"], [
            {"inputText": text, "inputLanguage": "English", "outputLanguage": "Hindi"}
            for text in BATCH_INPUT
        ])
        self.assertEqual(samples["transliterate"], {
            "inputText": BATCH_HINDI[1], "inputScript": "Devanagari", "outputScript": "Kannada"})
        speech = {"text": KANNADA_TRANSLATION, "language": "Kannada", "voiceStyle": "Neutral", "speechRate": 1}
        self.assertEqual(samples["tts"], dict(speech, voiceName="kn-f1", ttsModelType="TTS v3"))
        self.assertEqual(samples["translate-speak"], dict(speech, translateToLanguage="English",
                                                         voiceName="en-kn-f1", ttsModelType="TTS v2"))

    def test_postman_collection_uses_same_contract(self):
        collection = json.loads((ROOT / "postman/Bhashini.postman_collection.json").read_bytes())
        self.assertTrue(collection["info"]["schema"].endswith("/v2.1.0/collection.json"))
        self.assertEqual(collection["auth"]["type"], "apikey")
        self.assertEqual({pair["key"]: pair["value"] for pair in collection["auth"]["apikey"]},
                         {"key": "X-API-KEY", "value": "{{BHASHINI_API_KEY}}", "in": "header"})
        self.assertCountEqual([item["name"] for item in collection["item"]], PATHS.keys())
        for item in collection["item"]:
            task, request = item["name"], item["request"]
            self.assertFalse(item["protocolProfileBehavior"]["followRedirects"])
            self.assertNotIn("auth", request)
            self.assertEqual(request["url"], "https://tts.bhashini.ai/v1/" + PATHS[task])
            self.assertEqual(request["method"], "POST")
            body = request["body"]
            if task in UPLOADS:
                file, mime, fields = UPLOADS[task]
                parts = body["formdata"]
                self.assertEqual(parts[-1], {"key": "file", "type": "file", "contentType": mime, "src": "samples/" + file})
                self.assertEqual({p["key"]: p["value"] for p in parts[:-1]}, fields)
                self.assertTrue((SAMPLES / file).is_file())
            elif task == "pdf":
                self.assertEqual(body["file"]["src"], "samples/documents/scan.xml")
                self.assertEqual(request["header"][0]["value"], "application/xml; charset=utf-8")
            else:
                self.assertEqual(json.loads(body["raw"]), json.loads((SAMPLES / "requests" / (task + ".json")).read_bytes()))
                self.assertEqual(request["header"], [{"key": "Content-Type", "value": "application/json"}])
