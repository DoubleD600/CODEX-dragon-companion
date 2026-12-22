import base64
from io import BytesIO
import json
from threading import Event
import unittest
from urllib.error import HTTPError
from unittest.mock import Mock, patch
from email.message import Message

from dragon_companion import speech_api as api


def stream(*events):
    return BytesIO(b"".join(json.dumps(e).encode() + b"\n" for e in events))


def audio(data):
    return {"event": "audio", "audio": base64.b64encode(data).decode()}


FINAL = {"event":"final", "is_final":True, "reason":"TTS_STREAM_FINAL_REASON_CLOSED"}


class DoubaoSpeechTests(unittest.TestCase):
    def test_v3_request_has_own_protocol(self):
        req = api.request_for("doubao3", {"key":"placeholder"}, "你好")
        self.assertEqual(req.full_url, "https://voice.cn-beijing.volces.com/api/v3/text-to-speech/multi_female_tuanzi_v3_uranus_bigtts/streaming")
        headers = {k.lower():v for k,v in req.header_items()}
        self.assertEqual(headers["x-api-key"], "placeholder")
        self.assertIn("x-request-id", headers)
        self.assertNotIn("x-api-resource-id", headers)
        self.assertEqual(json.loads(req.data), {"text":"你好", "model_id":"doubao-seed-tts-3.0", "output_format":{"format":"pcm","sample_rate":24000},"enable_subtitle":False})
        for voice in ("../abc", "https://bad", "名字"):
            with self.subTest(voice=voice), self.assertRaises(api.SpeechError):
                api.request_for("doubao3", {"key":"placeholder","voice":voice}, "你好")

    def test_legacy_request_unchanged(self):
        req = api.request_for("doubao", {"key":"placeholder","model":"seed-icl-2.0","voice":"S_example"}, "你好")
        self.assertEqual(req.full_url, "https://openspeech.bytedance.com/api/v3/tts/unidirectional")
        self.assertEqual({k.lower():v for k,v in req.header_items()}["x-api-resource-id"], "seed-icl-2.0")
        self.assertEqual(json.loads(req.data)["req_params"]["speaker"], "S_example")
        self.assertEqual(api.parse("doubao", stream({"code":0,"data":"AQACAA=="},{"code":20000000}), Event()), (b"\x01\x00\x02\x00", True))

    def test_stream_audio_final_and_alignment(self):
        data = stream({"event":"ready"}, audio(b"\x01\x00"), {"event":"alignment"}, audio(b"\x02\x00"), FINAL)
        self.assertEqual(api.parse("doubao3", data, Event()), (b"\x01\x00\x02\x00", True))

    def test_stream_failure_and_cancellation(self):
        for data in (stream(audio(b"\x01\x00")), stream(FINAL), stream(audio(b"x"), FINAL), stream(audio(b"\x01\x00"), {"event":"final","is_final":True,"reason":"failure"})):
            with self.assertRaises(api.SpeechError):
                api.parse("doubao3", data, Event())
        canceled = Event()
        canceled.set()
        self.assertEqual(api.parse("doubao3", stream(audio(b"\x01\x00")), canceled), (b"",False))

    def test_errors_expose_bounded_identifiers_only(self):
        err = {"code":"permission_denied","message":"sensitive-test-information","request_id":"test-request-123"}
        with self.assertRaises(api.SpeechError) as ctx:
            api.parse("doubao3", stream({"event":"error","error":err}), Event())
        self.assertIn("permission_denied", str(ctx.exception))
        self.assertNotIn("sensitive-test-information", str(ctx.exception))
        headers = Message()
        headers["X-Tt-Logid"] = "test-request-456"
        exc = HTTPError("https://openspeech.bytedance.com/",403,"Forbidden",headers,stream({"header":{"code":45000030,"message":"hidden"}}))
        with patch.object(api,"client",return_value=Mock(open=Mock(side_effect=exc))):
            with self.assertRaises(api.SpeechError) as ctx:
                api.fetch("doubao",{"key":"placeholder"},"你好",Event())
        self.assertIn("45000030",str(ctx.exception))
        self.assertIn("test-request-456",str(ctx.exception))
        self.assertNotIn("hidden",str(ctx.exception))

    def test_voice_settings_keep_v2_and_v3_independent(self):
        from types import SimpleNamespace
        from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout
        from dragon_companion import speech
        from dragon_companion.voice_page import VoicePage
        app = QApplication.instance() or QApplication([])
        dialog = QDialog()
        dialog.feedback = Mock()
        dialog.w = SimpleNamespace(
            profiles={"doubao": {**api.defaults("doubao"), "key":"old-placeholder"}},
            voice=speech.options({"mode":"tts","provider":"doubao"}),
            pet_name="龙龙", audio=SimpleNamespace(stop=Mock(),preview=False))
        try:
            page = VoicePage(dialog,QVBoxLayout(dialog))
            page.vendor.setCurrentIndex(page.vendor.findData("doubao3"))
            self.assertEqual(page.model.text(),"doubao-seed-tts-3.0")
            self.assertEqual(page.secret.text(),"")
            page.secret.setText("new-placeholder")
            choices, profiles = page.values()
            self.assertEqual(choices["provider"],"doubao3")
            self.assertEqual(profiles["doubao"]["key"],"old-placeholder")
            self.assertEqual(profiles["doubao3"]["key"],"new-placeholder")
            page.vendor.setCurrentIndex(page.vendor.findData("doubao"))
            self.assertEqual(page.secret.text(),"old-placeholder")
        finally:
            dialog.close()


if __name__ == "__main__":
    unittest.main()
