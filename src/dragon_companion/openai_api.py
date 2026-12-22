"""Sign in with ChatGPT public endpoints, including the OSS Responses stream."""
from __future__ import annotations

import json
import re
import ssl
import sys
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPSHandler

ISSUER = "https://auth.openai.com"
CONFIG = ISSUER + "/.well-known/openid-configuration"
JWKS = ISSUER + "/.well-known/jwks.json"
AUTHORIZE = ISSUER + "/api/accounts/authorize"
TOKEN = ISSUER + "/api/accounts/oauth/token"
REVOKE = ISSUER + "/api/accounts/oauth/revoke"
API = "https://api.openai.com/v1"
USAGE = "https://chatgpt.com/settings/usage"
PLAN = "chatgpt.tokens.use.direct"
LIMIT = "subscription_sharing_usage_limit_exceeded"
CLOSED = {"invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired",
          "refresh_token_invalidated", "refresh_token_reused", "token_revoked"}
MAX = 2 * 1024 * 1024


class Problem(Exception):
    """Messages shown to the user never interpolate a URL, credential or upstream text."""
    def __init__(self, message, code="", *, status=0, request_id="", param="", shape=""):
        super().__init__(message)
        self.code, self.status, self.request_id = code, status, request_id
        self.param, self.shape = param, shape


def check(cancel):
    if cancel.is_set():
        raise Problem("已取消。", "cancelled")


def failure(data, status=0, request_id=""):
    data = data if isinstance(data, dict) else {}
    details = data.get("error", data)
    if isinstance(details, str):
        details = {"code": details}
    details = details if isinstance(details, dict) else {}
    code = details.get("code")
    if not isinstance(code, str) or not re.fullmatch("[a-z_0-9]{1,100}", code):
        code = ""
    if code == LIMIT:
        msg = "ChatGPT 套餐或本应用已达到用量上限。请先管理用量，再手动开启 AI。"
    elif code == "subscription_sharing_user_not_eligible":
        msg = "当前账号或工作区暂不支持在本应用中使用 ChatGPT 套餐。"
    elif code == "subscription_sharing_unsupported_capability":
        msg = "当前模型不接受这类请求。请换一个可用模型。"
    elif code in CLOSED or code in ("access_denied", "invalid_client"):
        msg = "授权已失效或未完成，请重新登录。"
    elif status == 401:
        msg = "ChatGPT 未接受授权。请检查账号和套餐权限，必要时重新登录。"
    elif status == 403 or code.startswith("chatpass_v2_"):
        msg = "当前权限、工作区或服务地区不允许这次请求。"
    elif status == 429:
        msg = "请求太频繁，稍后再试。"
    elif status >= 500 or code.endswith("_unavailable"):
        msg = "ChatGPT 服务暂不可用，登录已保留。请稍后再试。"
    else:
        msg = "ChatGPT 未能完成这次请求。请稍后再试。"
    shape = "detail" if "detail" in data else "error" if "error" in data else "other"
    return Problem(msg, code, status=status, request_id=request_id, param=details.get("param"), shape=shape)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _fetch(url, data, headers, timeout):
    context = ssl.create_default_context()
    if sys.platform == "darwin":
        import certifi
        context.load_verify_locations(certifi.where())
    client = build_opener(NoRedirect(), HTTPSHandler(context=context))
    return client.open(Request(url, data=data, headers=headers), timeout=timeout)


def request(url, *, form=None, payload=None, bearer="", cancel=None, preview=None):
    if url not in (CONFIG, JWKS, TOKEN, REVOKE, API + "/models", API + "/responses"):
        raise ValueError("Unknown OpenAI endpoint")
    stream = url == API + "/responses"
    if bool(bearer) != url.startswith(API + "/") or (form is not None) != (url in (TOKEN, REVOKE)):
        raise ValueError("Invalid credential destination")
    if cancel is not None:
        check(cancel)
    headers = {"User-Agent": "DragonCompanion", "Accept": "text/event-stream" if stream else "application/json"}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    data = None
    if form is not None:
        data = urlencode(form).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    if stream:
        data = json.dumps(payload, ensure_ascii=False).encode()
        headers["Content-Type"] = "application/json"
    try:
        with _fetch(url, data, headers, 35 if stream else 12) as response:
            if stream:
                return read_stream(response, cancel, response.headers.get("x-request-id", ""), preview)
            if url == REVOKE and response.status == 200:
                return {}
            raw = response.read(MAX + 1)
            if len(raw) > MAX:
                raise ValueError
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError
            return result
    except HTTPError as exc:
        with exc:
            try:
                info = json.loads(exc.read(65536))
            except (ValueError, OSError, RecursionError, HTTPException):
                info = {}
            raise failure(info, exc.code, exc.headers.get("x-request-id", "")) from None
    except (OSError, HTTPException):
        raise Problem("暂时连不上 OpenAI。请检查网络，稍后再试。", "network") from None
    except (ValueError, RecursionError):
        raise Problem("收到的响应不完整，请稍后再试。", "invalid_response") from None


def models(token, cancel):
    result = request(API + "/models", bearer=token, cancel=cancel).get("models")
    choices = []
    for row in result if isinstance(result, list) else []:
        if not isinstance(row, dict) or row.get("visibility") != "list":
            continue
        slug, name = row.get("slug"), row.get("display_name")
        if isinstance(slug, str) and 0 < len(slug) <= 160 and isinstance(name, str) and name.strip():
            choices.append((slug, name[:100]))
    if not choices:
        raise Problem("这个账号暂时没有可选模型。请检查 ChatGPT 套餐权限。", "no_models")
    return choices


def respond(token, model, instructions, messages, cancel, preview=None):
    return request(API + "/responses", bearer=token, cancel=cancel, preview=preview, payload={
        "reasoning": {"effort": "low"},
        "model": model, "instructions": instructions, "input": messages, "stream": True, "store": False,
    })


def read_stream(fp, cancel, request_id="", preview=None):
    """Preview text only. Commit only after response.completed."""
    next_preview = 0
    length = 0
    start, total, parts, fields = time.monotonic(), 0, [], []
    while True:
        check(cancel)
        line = fp.readline(MAX + 1)
        check(cancel)
        total += len(line)
        if total > 4 * MAX or len(line) > MAX or time.monotonic() - start > 120:
            raise Problem("这次回答太长或超时了。可以换个简短的问题。", "timeout")
        if not line and not fields:
            break
        line = line.rstrip(b"\r\n")
        if line.startswith(b"data:"):
            fields.append(line[5:].lstrip(b" "))
        if line or not fields:
            continue
        raw, fields = b"\n".join(fields), []
        if raw == b"[DONE]":
            break
        item = json.loads(raw)
        if not isinstance(item, dict):
            raise ValueError
        event = item.get("type")
        body = item.get("response")
        body = body if isinstance(body, dict) else {}
        if event in ("error", "response.failed"):
            raise failure(body or item, 200, request_id)
        if event == "response.incomplete":
            raise Problem("回答没有完成，未保存半条消息。", "incomplete")
        if event in ("response.output_text.delta", "response.refusal.delta") and isinstance(item.get("delta"), str):
            parts.append(item["delta"])
            length += len(item["delta"])
            if preview and length <= 8192 and time.monotonic() >= next_preview:
                preview("".join(parts))
                next_preview = time.monotonic() + .05
        if event == "response.completed":
            if body.get("error"):
                raise failure(body, 200, request_id)
            if body.get("status", "completed") != "completed":
                break
            final = []
            for message in body.get("output") or []:
                if not isinstance(message, dict) or message.get("type") != "message":
                    continue
                for part in message.get("content") or []:
                    if isinstance(part, dict) and part.get("type") in ("output_text", "refusal"):
                        value = part.get("text") or part.get("refusal")
                        if isinstance(value, str):
                            final.append(value)
            answer = "".join(final or parts).strip()
            if answer:
                return answer
            raise Problem("这次没有可显示的回复。", "empty")
    raise Problem("连接中断，没有保存未完成的回答。", "interrupted")
