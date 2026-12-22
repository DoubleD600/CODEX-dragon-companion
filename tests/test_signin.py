"""Offline OAuth interoperability. Fake OpenAI transport, real signed fixtures and loopback."""
import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPConnection
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from threading import Event
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from dragon_companion import openai_api as api, signin
from dragon_companion.accounts import Accounts

CONFIG = dict(issuer=api.ISSUER, authorization_endpoint=api.AUTHORIZE, token_endpoint=api.TOKEN,
              jwks_uri=api.JWKS, revocation_endpoint=api.REVOKE)
CLIENT = "oaiapp_example"
GRANT = dict(access_token="demo-a", refresh_token="demo-r", token_type="Bearer", expires_in=3600,
             scope=signin.SCOPES)
IDENTITY = dict(sub="subject-a", email="sample@example.invalid", aud=CLIENT, iss=api.ISSUER, nonce="sample")


class RegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.jwks = {"keys": [dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(cls.key.public_key())),
                                    kid="fixture", alg="RS256")]}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "private"
        self.book = Accounts(self.folder)
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.addCleanup(self.pool.shutdown)
        self.cancel = Event()
        self.queries = []
        self.params = None
        self.overrides = {}
        self.outcome = dict(client_id=CLIENT, code="example")
        self.token = GRANT.copy()
        self.callback = None
        self.transport = patch.object(api, "request", side_effect=self.fetch)
        self.transport.start()
        self.addCleanup(self.transport.stop)

    def sign(self, **change):
        now = int(time.time())
        claims = dict(IDENTITY, iat=now, exp=now+300)
        claims.update(change)
        return jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": "fixture"})

    def fetch(self, url, form=None, **kw):
        self.queries.append((url, form))
        if url == api.CONFIG:
            return CONFIG
        if url == api.JWKS:
            return self.jwks
        if url == api.TOKEN:
            if form.get("grant_type") == "refresh_token":
                return dict(self.token)
            self.assertEqual(form["client_id"], CLIENT)
            self.assertEqual(form["resource"], api.API)
            self.assertEqual(form["redirect_uri"], self.params["redirect_uri"])
            self.assertNotIn("client_secret", form)
            digest = sha256(form["code_verifier"].encode()).digest()
            self.assertEqual(base64.urlsafe_b64encode(digest).decode().rstrip("="), self.params["code_challenge"])
            self.assertTrue(self.book.path.is_file())
            self.assertEqual(Accounts(self.folder).data["host"], self.params["ext_agent_host_id"])
            return dict(self.token, id_token=self.sign(**dict({"nonce": self.params["nonce"]}, **self.overrides)))
        if url == api.REVOKE:
            return {}
        raise AssertionError("Unexpected destination")

    def browse(self, url):
        self.assertEqual(url.split("?")[0], api.AUTHORIZE)
        self.params = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        dest = urlsplit(self.params["redirect_uri"])
        self.assertEqual((dest.scheme, dest.hostname, dest.path), ("http", "127.0.0.1", "/auth/callback"))
        self.assertEqual(self.params["code_challenge_method"], "S256")
        self.assertIn(api.PLAN, self.params["scope"].split())
        def callback():
            # A wrong state must not consume the one-time listener.
            for state, expected in (("unrelated", 400), (self.params["state"], 200)):
                conn = HTTPConnection(dest.hostname, dest.port, timeout=4)
                try:
                    conn.request("GET", dest.path + "?" + urlencode(dict(self.outcome, state=state)))
                    response = conn.getresponse()
                    self.assertEqual(response.status, expected)
                    self.assertNotIn(b"example", response.read())
                finally:
                    conn.close()
        self.callback = self.pool.submit(callback)
        return True

    def login(self, selected=""):
        try:
            return self.book.login(selected, self.browse, self.cancel)
        finally:
            if self.callback:
                self.callback.result(6)

    def test_first_and_returning_sign_in_and_logout(self):
        self.assertTrue(self.login())
        old = self.params
        self.assertEqual(old["agent_name_hint"], "Dragon Companion")
        self.assertEqual(old["client_id"], "dynamic_agent_client")
        self.assertTrue(old["ext_agent_host_id"].startswith("urn:uuid:"))
        self.assertEqual(self.book.active, CLIENT)
        self.assertEqual(self.book.current["subject"], IDENTITY["sub"])
        self.book = Accounts(self.folder)
        if sys.platform == "win32":
            self.assertNotIn(b"demo-r", self.book.path.read_bytes())
        else:
            self.assertEqual(self.book.path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.folder.stat().st_mode & 0o777, 0o700)
        self.outcome.pop("client_id")
        self.assertTrue(self.login(CLIENT))
        self.assertNotIn("agent_name_hint", self.params)
        self.assertIn("id_token_hint", self.params)
        self.assertEqual(self.params["ext_agent_host_id"], old["ext_agent_host_id"])
        self.assertEqual(self.params["client_id"], CLIENT)
        for key in ("state", "nonce", "code_challenge"):
            self.assertNotEqual(self.params[key], old[key])
        self.assertTrue(self.book.logout(self.cancel))
        self.assertEqual(self.queries[-1], (api.REVOKE, dict(token="demo-r", token_type_hint="refresh_token",
                                                               client_id=CLIENT)))
        self.assertFalse(self.book.available)
        self.assertNotIn("id_token", Accounts(self.folder).current)
        self.assertTrue(self.login(CLIENT))
        self.assertNotIn("id_token_hint", self.params)

    def test_consent_refusal_callback_mismatch_and_cancel(self):
        for result in (dict(error="access_denied", code="example"), dict(code="example"),
                       dict(client_id=signin.REGISTER, code="oops")):
            self.outcome = result
            with self.assertRaises(api.Problem):
                self.login()
        self.assertNotIn(api.TOKEN, [q[0] for q in self.queries])
        self.assertFalse(self.book.available)
        self.cancel.set()
        with self.assertRaises(api.Problem):
            signin.authorize("host", {}, lambda url: self.fail(), self.cancel)

    def test_credentials_not_changed_by_failed_signin(self):
        self.assertTrue(self.login())
        before = self.book.current.copy()
        self.outcome["client_id"] = "oaiapp_other"
        with self.assertRaises(api.Problem):
            self.login(CLIENT)
        self.outcome["client_id"] = CLIENT
        self.overrides["sub"] = "another-subject"
        with self.assertRaises(api.Problem):
            self.login(CLIENT)
        self.assertEqual(Accounts(self.folder).current, before)

    def test_identity_constraints(self):
        for bad in ({"aud": "wrong"}, {"iss": "unrelated"}, {"nonce": "wrong"}, {"exp":1},
                    {"sub":""}, {"azp":"unrelated"}):
            with self.subTest(bad=bad), self.assertRaises(api.Problem):
                signin.identity(self.sign(**bad), CLIENT, "sample", self.cancel)
        with self.assertRaises(api.Problem):
            signin.identity("incomplete", CLIENT, "sample", self.cancel)

    def test_signed_in_without_permission(self):
        self.token["scope"] = "openid profile email"
        self.assertFalse(self.login())
        self.assertTrue(self.book.current["signed"])
        with self.assertRaises(api.Problem):
            self.book.access(self.cancel)
        self.token = GRANT.copy()
        self.assertTrue(self.login(CLIENT))
        self.assertEqual(self.params["prompt"], "consent")

    def test_one_refresh_across_concurrent_readers(self):
        self.assertTrue(self.login())
        self.book._save(dict(self.book.current, expires_at=1))
        self.token = dict(GRANT, access_token="replacement", refresh_token="next")
        self.token.pop("scope")
        self.queries.clear()
        results = list(self.pool.map(self.book.access, [self.cancel] * 5))
        self.assertEqual(results, ["replacement"] * 5)
        self.assertEqual(self.queries, [(api.TOKEN, dict(grant_type="refresh_token", client_id=CLIENT,
                                                        refresh_token="demo-r", resource=api.API))])
        self.assertEqual(Accounts(self.folder).current["refresh_token"], "next")

    def test_transient_and_terminal_refresh_error(self):
        self.login()
        self.book._save(dict(self.book.current, expires_at=1))
        for code, remains in (("network", True), ("invalid_grant", False)):
            with patch.object(api, "request", side_effect=api.Problem("",code)), self.assertRaises(api.Problem):
                self.book.access(self.cancel)
            self.assertEqual(Accounts(self.folder).available, remains)
        self.assertEqual(self.book.active, CLIENT)

    def test_revoke_unconfirmed_still_clears_tokens(self):
        self.login()
        with patch.object(api, "request", side_effect=api.Problem("","network")) as fetch:
            self.assertFalse(self.book.logout(self.cancel))
            self.assertEqual(fetch.call_count,2)
        self.assertFalse(self.book.available)

    def test_invalid_grant_retains_id_for_retry(self):
        def reject(url, **kw):
            if url == api.TOKEN:
                raise api.Problem("","invalid_grant")
            return self.fetch(url, **kw)
        with patch.object(api, "request", side_effect=reject), self.assertRaises(api.Problem):
            self.login()
        self.assertFalse(self.book.active)
        self.assertEqual(Accounts(self.folder).data["pending"], CLIENT)
        self.outcome.pop("client_id")
        self.assertTrue(self.login())
        self.assertEqual(self.params["client_id"], CLIENT)


def stream(*items):
    return BytesIO(b"".join(b"event: response\ndata: " + json.dumps(x).encode() + b"\n\n" for x in items))


class TransportTests(unittest.TestCase):
    def test_authorized_catalog_and_minimal_request(self):
        tokens = []
        def fetch(url, data, headers, _timeout):
            tokens.append((url, data, headers["Authorization"]))
            if url == api.API + "/models":
                result = {"models": [dict(slug=key, display_name=key.upper(), visibility=visibility)
                                     for key, visibility in (("b","list"), ("c","hidden"), ("a","list"))]}
                return BytesIO(json.dumps(result).encode())
            r = stream(dict(type="response.output_text.delta", delta="一"),
                       dict(type="response.completed", response={"output": [
                            {"type":"message","content":[{"type":"output_text","text":"一颗星"}]}]}))
            r.headers = {}
            return r
        c = Event()
        with patch.object(api, "_fetch", side_effect=fetch):
            self.assertEqual(api.models("demo", c), [("b","B"), ("a","A")])
            self.assertEqual(api.respond("demo","b","desktop", [{"role":"user","content":"Hi"}],c),"一颗星")
        self.assertEqual(tokens[0], (api.API + "/models",None,"Bearer demo"))
        self.assertEqual(tokens[1][0],api.API + "/responses")
        self.assertEqual(json.loads(tokens[1][1]), dict(model="b", instructions="desktop",
                         input=[dict(role="user",content="Hi")],store=False,stream=True,
                         reasoning={"effort":"low"}))

    def test_partial_stream_and_late_usage_error_never_succeed(self):
        delta = {"type":"response.output_text.delta","delta":"partial"}
        c = Event()
        for terminal, reason in (({}, "interrupted"), ({"type":"response.incomplete"},"incomplete"),
                   ({"type":"error","code":"denied"},"denied"),
                   ({"type":"response.failed","response":{"error":{"code":api.LIMIT}}},api.LIMIT)):
            with self.assertRaises(api.Problem) as failure:
                api.read_stream(stream(delta, terminal), c)
            self.assertEqual(failure.exception.code, reason)
        done = {"type":"response.completed"}
        self.assertEqual(api.read_stream(stream(delta, done), c), "partial")
        c.set()
        with self.assertRaises(api.Problem):
            api.read_stream(stream(delta, done), c)

    def test_no_redirect_or_untrusted_diagnostics(self):
        self.assertIsNone(api.NoRedirect().redirect_request(None,None,302,"",{},"https://example.invalid"))
        with self.assertRaises(ValueError):
            api.request(api.CONFIG, bearer="demo")
        for info, shape in (({"detail":"private content"}, "detail"),
                            ({"error":{"code":"denied","message":"private content"}}, "error")):
            bad = HTTPError(api.TOKEN, 403, "not allowed", {"x-request-id":"test"}, BytesIO(json.dumps(info).encode()))
            with patch.object(api, "_fetch", side_effect=bad), self.assertRaises(api.Problem) as exc:
                api.request(api.TOKEN, form={})
            self.assertNotIn("private", str(exc.exception))
            self.assertEqual((exc.exception.status, exc.exception.shape, exc.exception.request_id), (403, shape, "test"))
