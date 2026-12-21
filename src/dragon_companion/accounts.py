"""One active ChatGPT registration at a time. The pet process owns the profile lock."""
from __future__ import annotations

from datetime import datetime
import threading
import time
import uuid

from . import openai_api as api, private, signin
from .openai_api import Problem


def _timestamp(value):
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (ValueError, OSError, OverflowError):
            pass
    return 0


def grant(previous, tokens, client, nonce, cancel):
    stored = dict(previous)
    scopes = tokens.get("scope")
    if scopes is None and not nonce:
        scopes = " ".join(previous.get("scopes", []))
    if not isinstance(scopes, str):
        raise Problem("没有收到授权范围。请重新登录。", "scope")
    if nonce or tokens.get("id_token"):
        info = signin.identity(tokens.get("id_token", ""), client, nonce, cancel)
        if previous.get("subject") and info["sub"] != previous["subject"]:
            raise Problem("登录账号与保存的账号不符，未覆盖原授权。", "mismatch")
        email = info.get("email")
        stored.update(issuer=api.ISSUER, subject=info["sub"], id_token=tokens["id_token"],
                      email=email[:254] if isinstance(email, str) else "")
    stored.update(client_id=client, scopes=scopes.split(), signed=True)
    if api.PLAN not in stored["scopes"]:
        for k in ("access_token", "refresh_token", "expires_at"):
            stored.pop(k, None)
        return stored
    now = time.time()
    ttl = tokens.get("expires_in")
    if (str(tokens.get("token_type")).lower() != "bearer" or type(ttl) is not int or ttl <= 0
            or not all(isinstance(tokens.get(k), str) and tokens[k] for k in ("access_token", "refresh_token"))):
        raise Problem("未收到完整的套餐授权。请重新登录。", "tokens")
    stored.update(access_token=tokens["access_token"], refresh_token=tokens["refresh_token"],
                  saved_at=now, expires_at=now + ttl, earliest=_timestamp(tokens.get("earliest_refresh_at")))
    return stored


class Accounts:
    def __init__(self, folder):
        self.path = folder / "registrations.dat"
        self.lock = threading.Lock()
        self.data = private.read(self.path) if self.path.is_file() else {
            "host": "urn:uuid:" + str(uuid.uuid4()), "accounts": {}, "active": "", "pending": ""}
        if (not isinstance(self.data, dict) or not isinstance(self.data.get("accounts"), dict)
                or not isinstance(self.data.get("host"), str)
                or not self.data["host"].startswith("urn:uuid:")
                or any(not signin.issued(k) or not isinstance(v, dict) or v.get("client_id") != k
                       or not v.get("subject") for k, v in self.data["accounts"].items())):
            raise ValueError("Invalid account storage")

    @property
    def active(self):
        return self.data.get("active", "")

    @property
    def current(self):
        return self.data["accounts"].get(self.active, {})

    @property
    def available(self):
        return bool(self.current.get("access_token") and api.PLAN in self.current.get("scopes", []))

    def _commit(self, **changes):
        updated = dict(self.data, **changes)
        private.write(self.path, updated)
        self.data = updated

    def _save(self, record, **changes):
        accounts = self.data["accounts"].copy()
        accounts[record["client_id"]] = record
        self._commit(accounts=accounts, **changes)

    def login(self, selected, browse, cancel):
        previous = self.data["accounts"].get(selected, {})
        if selected and not previous:
            raise Problem("请选择有效的登录账号。")
        signin.discovery(cancel)
        if not self.path.is_file():
            self._commit()  # Persist the host before opening the system browser.
        if not selected and signin.issued(self.data.get("pending")):
            previous = {"client_id": self.data["pending"]}
        client, nonce, form = signin.authorize(self.data["host"], previous, browse, cancel)
        # Only an issued ID is retained before verification. It cannot become active here.
        if not selected:
            self._commit(pending=client)
        tokens = api.request(api.TOKEN, form=form, cancel=cancel)
        record = grant(self.data["accounts"].get(client, previous), tokens, client, nonce, cancel)
        api.check(cancel)
        self._save(record, active=client, pending="" if not selected else self.data.get("pending", ""))
        return self.available

    def clear_pending(self):
        self._commit(pending="")

    def switch(self, selected):
        if selected not in self.data["accounts"] or not self.data["accounts"][selected].get("signed"):
            raise Problem("请选择已登录的账号。")
        self._commit(active=selected)

    def mark_welcomed(self):
        self._save(dict(self.current, welcomed=True))

    def choose_model(self, model):
        self._save(dict(self.current, model=model))

    def _forget_tokens(self):
        keep = ("client_id", "subject", "issuer", "email", "model", "welcomed")
        self._save({k: v for k, v in self.current.items() if k in keep})

    def logout(self, cancel):
        token, client = self.current.get("refresh_token"), self.active
        confirmed = not token
        try:
            if token:
                for attempt in range(2):
                    try:
                        uri = signin.discovery(cancel).get("revocation_endpoint")
                        if uri != api.REVOKE:
                            break
                        api.request(uri, form=dict(token=token, client_id=client, token_type_hint="refresh_token"),
                                    cancel=cancel)
                        confirmed = True
                        break
                    except Problem as exc:
                        if attempt or (exc.status < 500 and exc.code != "network") or cancel.wait(.6):
                            break
        finally:
            self._forget_tokens()
        return confirmed

    def access(self, cancel):
        with self.lock:
            api.check(cancel)
            old = self.current
            if not self.available:
                raise Problem("请先登录并允许桌宠使用 ChatGPT 套餐。", "permission")
            now = time.time()
            if now + 90 < old["expires_at"] or now < min(old.get("earliest", 0), old["expires_at"]):
                return old["access_token"]
            try:
                new = api.request(api.TOKEN, form=dict(grant_type="refresh_token", client_id=self.active,
                                  refresh_token=old["refresh_token"], resource=api.API), cancel=cancel)
                # Finish persisting a rotation even when the pending question was cancelled.
                record = grant(old, new, self.active, "", threading.Event())
                self._save(record)
            except Problem as exc:
                if exc.code in api.CLOSED:
                    self._forget_tokens()
                raise
            api.check(cancel)
            if not self.available:
                raise Problem("套餐权限已变化，请重新授权。", "permission")
            return record["access_token"]
