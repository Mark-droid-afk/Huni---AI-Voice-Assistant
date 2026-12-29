"""Request limits and the stricter rules used when Huni is online (PUBLIC=1)."""
import hmac, os, time
from fastapi.responses import JSONResponse

AUTH = ("/api/login", "/api/signup", "/api/guest", "/api/passkey/start", "/api/passkey/finish")
AI = ("/api/chat", "/api/voice", "/api/upload", "/api/plan", "/api/screenshot", "/api/schedule", "/api/speak", "/api/docs")

def public():
    return os.getenv("PUBLIC") == "1"

def check_invite(invite):
    """Online, only people you gave the invite code to can create an account."""
    code = os.getenv("INVITE_CODE", "").strip()  # leave unset to let anyone sign up
    if public() and code and not hmac.compare_digest(invite.strip().encode(), code.encode()):
        raise ValueError("A valid invite code is needed to sign up.")

def install(app):
    hits = {}

    def over(key, limit, now):
        recent = [t for t in hits.get(key, []) if now - t < 60]
        hits[key] = recent + [now]
        return len(recent) >= limit

    @app.middleware("http")
    async def limit(request, call_next):
        path, now = request.url.path, time.time()
        if path.startswith("/api/"):
            ip = request.client.host if request.client else "?"
            token = request.headers.get("x-code", "")
            if len(hits) > 5000:
                hits.clear()
            blocked = over(("all", ip), 240, now)
            if path in AUTH:  # the shared cap still holds if someone fakes their address
                blocked = blocked or over(("auth", ip), 10, now) or over("auth-total", 60, now)
            if path in AI:
                blocked = blocked or over(("ai", token or ip), 20, now) or over("ai-total", 60, now)
            if blocked:
                return JSONResponse({"detail": "Too many requests. Wait a minute."}, 429)
        return await call_next(request)
