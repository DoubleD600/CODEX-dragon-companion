"""Opt-in speech only. No ChatGPT account, dialogue history or project data in a request."""
from base64 import b64decode
from dataclasses import dataclass
import json
from functools import lru_cache
import re
import ssl
import sys
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler, Request
from uuid import uuid4


@dataclass(frozen=True)
class Provider:
    title: str
    endpoint: str
    model: str
    voice: str
    hint: str


QWEN = "/api/v1/services/aigc/multimodal-generation/generation"
PROVIDERS = {
    "doubao": Provider("豆包语音 1.0 / 2.0", "https://openspeech.bytedance.com/api/v3/tts/unidirectional",
                       "seed-tts-2.0", "zh_female_vv_uranus_bigtts",
                       "填新版 API Key。复刻音色需填写对应资源 ID 和音色 ID。"),
    "doubao3": Provider("豆包语音 3.0", "https://voice.cn-beijing.volces.com/api/v3/text-to-speech/",
                        "doubao-seed-tts-3.0", "multi_female_tuanzi_v3_uranus_bigtts",
                        "使用已开通语音合成 3.0 的新版 API Key 和 3.0 音色 ID；与旧版独立配置。"),
    "qwen": Provider("阿里云百炼 · 北京", "https://dashscope.aliyuncs.com"+QWEN,
                     "qwen3-tts-flash", "Cherry", "使用百炼北京地域的密钥与千问语音合成模型。"),
    "qwen-intl": Provider("阿里云百炼 · 新加坡", "https://dashscope-intl.aliyuncs.com"+QWEN,
                          "qwen3-tts-flash", "Cherry", "使用百炼新加坡地域的密钥。不同地域的密钥独立保存。"),
    "mimo": Provider("小米 MiMo", "https://api.xiaomimimo.com/v1/chat/completions",
                     "mimo-v2.5-tts", "mimo_default", "填写语音合成模型和该模型支持的音色名。"),
    "eleven": Provider("ElevenLabs", "https://api.elevenlabs.io/v1/text-to-speech/",
                       "eleven_multilingual_v2", "JBFqnCBsd6RMkjVDRZzb", "使用 Voice ID，输入音色名称会导致合成失败。"),
    "openai": Provider("OpenAI Speech", "https://api.openai.com/v1/audio/speech", "gpt-4o-mini-tts",
                       "coral", "使用独立 API 密钥。旧版 Speech 模型计划于 2027 年 1 月 6 日停用。"),
    "custom": Provider("自定义 · OpenAI 兼容", "", "", "",
                       "填写完整的 /audio/speech 接口地址。仅限 HTTPS 或本机地址，更换地址需重填密钥。"),
    "system": Provider("系统朗读 · 离线", "", "", "", "使用操作系统已安装的声音，全程在本机朗读。"),
}
MAX_BYTES = 16*1024*1024


class SpeechError(Exception):
    """Only user-safe messages can reach the UI."""


def defaults(key):
    p = PROVIDERS[key]
    return dict(endpoint=p.endpoint, model=p.model, voice=p.voice, key="")


def checked(key, data):
    if key not in PROVIDERS:
        raise SpeechError("请选择语音服务。")
    if key == "system":
        return defaults(key)
    fields = {k: str(data.get(k, v)).strip() for k, v in defaults(key).items()}
    if key == "custom":
        try:
            parts = urlsplit(fields["endpoint"])
            local = parts.hostname in ("localhost", "127.0.0.1", "::1")
            if (not parts.hostname or parts.username is not None or parts.fragment or parts.query or
                    (parts.scheme != "https" and not (local and parts.scheme == "http")) or
                    re.search(r"[\s\\]", fields["endpoint"])):
                raise ValueError
            _ = parts.port
        except ValueError:
            raise SpeechError("请填写完整的 HTTPS 语音接口，不含密钥、账号或查询参数。") from None
    else:
        fields["endpoint"] = PROVIDERS[key].endpoint
    if not fields["key"] and key != "custom":
        raise SpeechError("请先填写这个语音服务的 API Key。")
    if not fields["model"] or not fields["voice"]:
        raise SpeechError("请补全模型或资源 ID 和音色。")
    if not all(s.isascii() and not re.search(r"[\s\x00-\x1f\x7f]", s)
               for s in [fields["key"], fields["model"]]):
        raise SpeechError("密钥和模型标识请使用英文字符，不含空格或换行。")
    if key == "doubao3" and not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", fields["voice"]):
        raise SpeechError("请填写豆包 3.0 的音色 ID（不是音色名或 URL）。")
    return fields


def request_for(key, conf, text):
    c = checked(key, conf)
    url, model, voice, secret = (c[k] for k in ("endpoint", "model", "voice", "key"))
    headers = {"Content-Type": "application/json", "User-Agent": "DragonCompanion-Speech/3.1"}
    if key == "doubao":
        headers.update({"X-Api-Key":secret, "X-Api-Resource-Id":model, "X-Api-Request-Id":str(uuid4())})
        body = {"user":{"uid":"desktop-pet"}, "req_params":{"speaker":voice, "text":text,
                "audio_params":{"format":"pcm", "sample_rate":24000}}}
    elif key == "doubao3":
        url += quote(voice, safe="") + "/streaming"
        headers.update({"X-Api-Key":secret, "X-Request-Id":str(uuid4())})
        body = {"text":text, "model_id":model,
                "output_format":{"format":"pcm", "sample_rate":24000},
                "enable_subtitle":False}
    elif key in ("qwen", "qwen-intl"):
        headers.update({"Authorization":"Bearer "+secret, "X-DashScope-SSE":"enable"})
        body = {"model":model, "input":{"text":text, "voice":voice, "language_type":"Auto"}}
    elif key == "mimo":
        headers["api-key"] = secret
        body = {"model":model, "messages":[{"role":"assistant", "content":text}],
                "audio":{"voice":voice, "format":"wav"}}
    elif key == "eleven":
        headers["xi-api-key"] = secret
        url += quote(voice, safe="")+"?output_format=mp3_44100_128"
        body = {"text":text, "model_id":model}
    elif key in ("openai", "custom"):
        if secret:
            headers["Authorization"] = "Bearer "+secret
        body = {"model":model, "voice":voice, "input":text, "response_format":"wav"}
    else:
        raise SpeechError("请选择在线语音服务。")
    return Request(url, json.dumps(body, ensure_ascii=False).encode(), headers)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


@lru_cache(maxsize=1)
def client():
    ctx = ssl.create_default_context()
    if sys.platform == "darwin":
        import certifi
        ctx.load_verify_locations(certifi.where())
    return build_opener(NoRedirect(), HTTPSHandler(context=ctx))


def chunks(text):
    """Bound synthesis latency and preserve punctuation for intonation."""
    text = text.strip()
    while text:
        if len(text) <= 130:
            yield text
            return
        marks = list(re.finditer(r"[。！？.!?\n，；,;]\s*", text[:130]))
        cut = marks[-1].end() if marks and marks[-1].end() > 28 else 130
        yield text[:cut]
        text = text[cut:].lstrip()


def parse(key, response, cancel):
    """Return raw mono 24 kHz samples or one encoded recording, never provider URLs."""
    if key in ("doubao", "doubao3", "qwen", "qwen-intl"):
        result = bytearray()
        budget = MAX_BYTES
        closed = False
        while not cancel.is_set():
            line = response.readline(budget+1)
            if not line:
                break
            budget -= len(line)
            if budget < 0:
                raise SpeechError("这段语音过长，请换一句短些的话。")
            line = line.strip().removeprefix(b"data:").strip()
            if not line.startswith(b"{"):
                continue
            item = json.loads(line)
            if key == "doubao":
                if item.get("code") not in (0, 20000000, "0", "20000000"):
                    raise SpeechError("豆包未能合成，请核对密钥、资源 ID 和音色授权。")
                data = item.get("data")
            elif key == "doubao3":
                event = item.get("event")
                if event == "error":
                    raise SpeechError("豆包 3.0 合成失败。" + doubao_diagnostic(item.get("error")))
                if event == "final":
                    closed = item.get("reason") == "TTS_STREAM_FINAL_REASON_CLOSED" and item.get("is_final") is True
                    break
                if event != "audio":
                    continue
                data = item.get("audio")
                if not isinstance(data, str):
                    raise SpeechError("豆包 3.0 返回了无效音频。")
            else:
                if item.get("code") or item.get("error"):
                    raise SpeechError("百炼未能合成，请核对地域、模型与音色。")
                data = (item.get("output", {}).get("audio") or {}).get("data")
            if data:
                result.extend(b64decode(data, validate=True))
        if key == "doubao3" and not closed and not cancel.is_set():
            raise SpeechError("豆包 3.0 的音频流未正常结束，请重试。")
        binary = bytes(result)
        raw = key == "doubao3" or not binary.startswith((b"RIFF", b"ID3", b"OggS", b"fLaC"))
    else:
        binary, raw = response.read(MAX_BYTES+1), False
        if len(binary) > MAX_BYTES:
            raise SpeechError("返回的语音太长，请先试一句短些的话。")
        if key == "mimo":
            binary = b64decode(json.loads(binary)["choices"][0]["message"]["audio"]["data"], validate=True)
    if cancel.is_set():
        return b"", False
    if not binary or (raw and len(binary) % 2):
        raise SpeechError("没有收到有效的音频，请检查模型和音色。")
    return binary, raw


def doubao_diagnostic(detail, request_id=""):
    """Expose only bounded identifiers; never echo provider messages or secrets."""
    detail = detail if isinstance(detail, dict) else {}
    code = str(detail.get("code", ""))
    rid = str(detail.get("request_id") or request_id)
    parts = []
    if re.fullmatch(r"(?:[0-9]{1,12}|[A-Za-z][A-Za-z0-9_]{0,63})", code):
        parts.append("错误码 " + code)
    if re.fullmatch(r"[A-Za-z0-9_-]{8,100}", rid):
        parts.append("请求编号 " + rid)
    return ("（" + "，".join(parts) + "）") if parts else ""


def fetch(key, conf, text, cancel):
    req = request_for(key, conf, text)
    if cancel.is_set():
        return b"", False
    try:
        with client().open(req, timeout=18) as response:
            return parse(key, response, cancel)
    except HTTPError as exc:
        detail = ""
        try:
            if key in ("doubao", "doubao3"):
                request_id = exc.headers.get("X-Tt-Logid", "") if exc.headers else ""
                try:
                    error = json.loads(exc.read(8192))
                    error = error.get("error", error.get("header", error)) if isinstance(error, dict) else {}
                except (OSError, ValueError):
                    error = {}
                detail = doubao_diagnostic(error, request_id)
        finally:
            exc.close()
        hint = {401:"请核对密钥", 403:"请核对模型、服务开通及音色授权", 429:"请求过快或额度不足",
                404:"请核对接口地址、模型与音色"}.get(exc.code,"请核对接口、模型和音色")
        raise SpeechError(f"语音请求未成功（{exc.code}），{hint}。{detail}") from None
    except OSError:
        raise SpeechError("语音服务连接失败，请检查地址或网络。") from None
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        raise SpeechError("语音服务返回格式不匹配，请检查模型或接口。") from None
