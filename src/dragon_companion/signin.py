"""Public-client, system-browser OAuth with an ephemeral local callback."""
from __future__ import annotations

import base64
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import re
import secrets
import time
from urllib.parse import parse_qs, urlencode, urlsplit

from . import openai_api as api
from .openai_api import Problem

REGISTER = "dynamic_agent_client"
SCOPES = "openid profile email offline_access resource.invoke " + api.PLAN
PATH = "/auth/callback"


def discovery(cancel):
    config = api.request(api.CONFIG, cancel=cancel)
    required = {"issuer": api.ISSUER, "authorization_endpoint": api.AUTHORIZE,
                "token_endpoint": api.TOKEN, "jwks_uri": api.JWKS}
    if any(config.get(k) != v for k, v in required.items()):
        raise Problem("登录服务配置有变化。请检查桌宠更新。", "discovery")
    return config


def issued(value):
    return isinstance(value, str) and value != REGISTER and bool(re.fullmatch(r"[a-zA-Z0-9._~-]{1,256}", value))


def identity(encoded, client, nonce, cancel):
    import jwt
    try:
        header = jwt.get_unverified_header(encoded)
        if not header.get("kid") or header.get("alg") != "RS256":
            raise ValueError
        certs = api.request(api.JWKS, cancel=cancel)
        key = next(k for k in certs["keys"] if k["kid"] == header["kid"] and k.get("kty") == "RSA"
                   and k.get("use", "sig") == "sig" and k.get("alg", "RS256") == "RS256")
        public = jwt.PyJWK.from_dict(key, algorithm="RS256").key
        required = ["exp", "iat", "sub", "iss", "aud"] + (["nonce"] if nonce else [])
        info = jwt.decode(encoded, public, algorithms=["RS256"], audience=client, issuer=api.ISSUER,
                          options={"require": required})
        if (not isinstance(info["sub"], str) or not info["sub"] or info.get("azp", client) != client
                or (nonce and not secrets.compare_digest(info["nonce"], nonce))):
            raise ValueError
        return info
    except (jwt.PyJWTError, KeyError, TypeError, StopIteration, ValueError, AttributeError, OverflowError):
        raise Problem("无法核实登录身份。请检查系统时间后重新登录。", "identity") from None


class Listener(HTTPServer):
    allow_reuse_address = False
    timeout = .2
    result = None

    def handle_error(self, request, client_address):
        # The default traceback can contain the full authorization callback.
        pass

    def get_request(self):
        conn, address = super().get_request()
        conn.settimeout(1)
        return conn, address


class Callback(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        srv = self.server
        url = urlsplit(self.path)
        if (url.path != PATH or url.netloc or len(self.path) > 16384
                or self.headers.get("Host") != f"127.0.0.1:{srv.server_port}"):
            return self.send_error(404)
        try:
            parsed = parse_qs(url.query, max_num_fields=20, keep_blank_values=True)
            if (any(len(v) != 1 for v in parsed.values())
                    or not secrets.compare_digest(parsed["state"][0], srv.state)):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return self.send_error(400)
        srv.result = {k: v[0] for k, v in parsed.items() if k in {"client_id", "code", "error"}}
        body = ("<!doctype html><meta charset=utf-8><title>Dragon Companion</title>"
                "<h2>可以关掉这个页面了</h2><p>请回到桌宠查看登录结果。</p>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def authorize(host, previous, browse, cancel, timeout=240):
    """The saved client is optional. A pending registration never replaces active credentials."""
    registered = previous.get("client_id")
    nonce, verifier, state = (secrets.token_urlsafe(48) for _ in range(3))
    challenge = base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    with Listener(("127.0.0.1", 0), Callback) as srv:
        srv.state = state
        callback = f"http://127.0.0.1:{srv.server_port}{PATH}"
        params = dict(client_id=registered or REGISTER, ext_agent_host_id=host, response_type="code",
                      redirect_uri=callback, scope=SCOPES, resource=api.API, state=state, nonce=nonce,
                      code_challenge_method="S256", code_challenge=challenge)
        if not registered:
            params["agent_name_hint"] = "Dragon Companion"
        else:
            if previous.get("id_token"):
                params["id_token_hint"] = previous["id_token"]
            if previous.get("signed") and api.PLAN not in previous.get("scopes", []):
                params["prompt"] = "consent"
        api.check(cancel)
        if browse(api.AUTHORIZE + "?" + urlencode(params)) is False:
            raise Problem("没有打开浏览器。请检查默认浏览器设置。", "browser")
        until = time.monotonic() + timeout
        while srv.result is None:
            api.check(cancel)
            if time.monotonic() >= until:
                raise Problem("登录等待超时，请重新登录。", "timeout")
            srv.handle_request()
        result = srv.result
    api.check(cancel)
    if "error" in result:
        raise Problem("没有完成授权，原来的登录状态未改变。", "declined")
    client = result.get("client_id", registered)
    if not issued(client) or (registered and client != registered) or not result.get("code"):
        raise Problem("登录回调不完整或账号不匹配，请重新登录。", "callback")
    return client, nonce, dict(grant_type="authorization_code", client_id=client, code=result["code"],
                               code_verifier=verifier, redirect_uri=callback, resource=api.API)
