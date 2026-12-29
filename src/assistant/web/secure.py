"""Passkey sign-in, push notifications and smart devices."""
import base64, json, secrets, sqlite3, threading, time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
import requests
from fastapi import Depends, Header, HTTPException, Request
from ..domain.models import Skill
from ..infrastructure.database import SqliteRepository
from ..skills.reminders import next_due

PUSH_HOSTS = ("fcm.googleapis.com", "updates.push.services.mozilla.com", ".notify.windows.com", ".push.apple.com")

def allowed_push(url):
    parts = urlparse(url)
    host = parts.hostname or ""
    return parts.scheme == "https" and any(host == h or (h.startswith(".") and host.endswith(h)) for h in PUSH_HOSTS)

def device_skill(path="devices.json"):
    """devices.json is edited by the owner only, so the AI can never invent an address."""
    def control(name, action):
        file = Path(path)
        devices = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
        url = devices.get(name.lower(), {}).get(action.lower())
        if not url:
            return f"Known devices: {', '.join(devices) or 'none, add them to devices.json'}"
        requests.get(url, timeout=5).raise_for_status()
        return f"Turned {action} {name}."
    return Skill("control_device", "Turn the user's smart plug or light on or off", control,
                 {"name": "device name", "action": "on or off"})

def register(app, auth, accounts):
    challenges = {}

    def db():
        con = accounts._db()
        con.execute("CREATE TABLE IF NOT EXISTS passkeys(id BLOB PRIMARY KEY, name TEXT, key BLOB, count INTEGER)")
        con.execute("CREATE TABLE IF NOT EXISTS push(endpoint TEXT PRIMARY KEY, name TEXT, data TEXT)")
        return con

    def run(sql, args=()):
        con = db()
        try:
            with con:
                return con.execute(sql, args).fetchall()
        finally:
            con.close()

    def who(token):
        session = accounts.sessions.get(token)
        if not session or session[0] == "guest":
            raise HTTPException(400, "Sign in with an account first")
        return session[0]

    def site(request):
        return request.url.hostname, request.headers.get("origin") or str(request.base_url).rstrip("/")

    def remember(challenge, name):
        key = secrets.token_urlsafe(16)
        for old, value in list(challenges.items()):
            if time.time() - value[2] > 300:
                challenges.pop(old, None)
        challenges[key] = (challenge, name, time.time())
        return key

    @app.post("/api/passkey/new", dependencies=[Depends(auth)])
    def new_passkey(request: Request, x_code: str = Header("")):
        from webauthn import generate_registration_options, options_to_json
        from webauthn.helpers.structs import AuthenticatorSelectionCriteria as Criteria, ResidentKeyRequirement as Resident, UserVerificationRequirement as Verify
        name = who(x_code)
        options = generate_registration_options(rp_id=site(request)[0], rp_name="Huni", user_name=name, user_id=name.encode(),
            authenticator_selection=Criteria(resident_key=Resident.REQUIRED, user_verification=Verify.REQUIRED))
        return {"ticket": remember(options.challenge, name), "options": json.loads(options_to_json(options))}

    @app.post("/api/passkey/save", dependencies=[Depends(auth)])
    def save_passkey(body: dict, request: Request, x_code: str = Header("")):
        from webauthn import verify_registration_response
        challenge, name, at = challenges.pop(body.get("ticket"), (None, None, 0))
        if name != who(x_code) or time.time() - at > 300:
            raise HTTPException(400, "That request expired")
        rp, origin = site(request)
        try:
            found = verify_registration_response(credential=body["credential"], expected_challenge=challenge,
                expected_rp_id=rp, expected_origin=origin, require_user_verification=True)
        except Exception:
            raise HTTPException(400, "Passkey was not accepted")
        run("INSERT OR REPLACE INTO passkeys VALUES(?,?,?,?)", (found.credential_id, name, found.credential_public_key, found.sign_count))
        return {}

    @app.post("/api/passkey/start")
    def start(request: Request):
        from webauthn import generate_authentication_options, options_to_json
        from webauthn.helpers.structs import UserVerificationRequirement as Verify
        options = generate_authentication_options(rp_id=site(request)[0], user_verification=Verify.REQUIRED)
        return {"ticket": remember(options.challenge, None), "options": json.loads(options_to_json(options))}

    @app.post("/api/passkey/finish")
    def finish(body: dict, request: Request):
        from webauthn import verify_authentication_response
        challenge, _, at = challenges.pop(body.get("ticket"), (None, None, 0))
        rp, origin = site(request)
        try:
            raw = body["credential"]["id"]
            key_id = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
            name, public, count = run("SELECT name,key,count FROM passkeys WHERE id=?", (key_id,))[0]
            assert challenge and time.time() - at <= 300
            found = verify_authentication_response(credential=body["credential"], expected_challenge=challenge, expected_rp_id=rp,
                expected_origin=origin, credential_public_key=public, credential_current_sign_count=count, require_user_verification=True)
        except Exception:
            raise HTTPException(400, "Passkey sign-in failed")
        run("UPDATE passkeys SET count=? WHERE id=?", (found.new_sign_count, key_id))
        return accounts.open(name, run("SELECT file FROM users WHERE name=?", (name,))[0][0])

    def vapid():
        from py_vapid import Vapid02
        from cryptography.hazmat.primitives import serialization as s
        path = accounts.folder / "vapid.pem"
        accounts.folder.mkdir(exist_ok=True)
        if not path.exists():
            made = Vapid02()
            made.generate_keys()
            made.save_key(str(path))
        public = Vapid02.from_file(str(path)).public_key.public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint)
        return str(path), base64.urlsafe_b64encode(public).decode().rstrip("=")

    @app.get("/api/push/key", dependencies=[Depends(auth)])
    def push_key():
        return {"key": vapid()[1]}

    @app.post("/api/push/subscribe", dependencies=[Depends(auth)])
    def subscribe(body: dict, x_code: str = Header("")):
        if not allowed_push(str(body.get("endpoint", ""))) or len(json.dumps(body)) > 2000:
            raise HTTPException(400, "Unsupported push service")
        run("INSERT OR REPLACE INTO push VALUES(?,?,?)", (body["endpoint"], who(x_code), json.dumps(body)))
        return {}

    def send_due():
        from pywebpush import webpush
        now = f"{datetime.now():%Y-%m-%dT%H:%M}"
        for name, file in run("SELECT DISTINCT users.name, users.file FROM users JOIN push ON push.name=users.name"):
            repo = SqliteRepository(file)
            for item_id, text, due, _ in repo.list("reminder"):
                when, _, repeat = due.partition("|")
                if not when or when > now:
                    continue
                repo.advance(item_id, f"{next_due(when, repeat)}|{repeat}" if repeat else "")
                for endpoint, data in run("SELECT endpoint,data FROM push WHERE name=?", (name,)):
                    try:
                        webpush(json.loads(data), text, vapid_private_key=vapid()[0], vapid_claims={"sub": "mailto:huni@example.com"}, timeout=10)
                    except Exception as error:
                        if "410" in str(error) or "404" in str(error):
                            run("DELETE FROM push WHERE endpoint=?", (endpoint,))
            repo.db.close()

    def loop():
        while True:
            time.sleep(30)
            try:
                if (accounts.folder / "users.db").exists():
                    send_due()
            except Exception as error:
                print("Push:", error)

    threading.Thread(target=loop, daemon=True).start()
