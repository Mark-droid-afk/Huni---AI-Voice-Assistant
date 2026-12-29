import hmac, os, tempfile, threading
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from ..application.assistant import Assistant
from ..infrastructure.database import SqliteRepository
from ..infrastructure.history import JsonHistory
from ..skills import life, more, plus, productivity, web
from ..skills.reminders import next_due
from . import extras, limits, secure
from .accounts import Accounts, Current, current

KINDS = ("task", "reminder", "note", "expense", "class", "budget", "goal", "saving", "grocery", "habit", "check", "chore", "date", "place", "owed", "owe",
         "packing", "journal", "sub", "focus", "card", "bill", "medicine", "doc")
SERVER_ONLY = ("set_timer", "set_alarm", "pomodoro", "search_in_files")

class Login(BaseModel):
    username: str = Field(max_length=20)
    password: str = Field(max_length=100)
    invite: str = Field("", max_length=100)

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

class Item(BaseModel):
    kind: str
    text: str = Field(min_length=1, max_length=500)
    due: str = ""
    amount: float = 0
    start: str = ""

def build_assistant(llm, repo, history=None):
    skills = [*productivity.build(repo, print), *web.build(repo), *more.build(repo), *life.build(repo)]
    assistant = Assistant(llm, skills, history)
    plus.install(assistant, repo)
    for name in SERVER_ONLY:
        assistant.skills.pop(name, None)
    assistant.facts = lambda: [r[1] for r in repo.list("fact")]
    return assistant

def create_app(llm=None, repo=None, history=None):
    load_dotenv()
    code = os.getenv("HUNI_CODE", "")
    if not limits.public() and len(code) < 8:
        raise RuntimeError("Set HUNI_CODE (8+ characters) in .env")
    if llm is None:
        from ..infrastructure.fallback import FallbackLLM
        llm = FallbackLLM()
    repo = repo or SqliteRepository()
    owner = (repo, build_assistant(llm, repo, history or JsonHistory()), threading.Lock())
    accounts = Accounts(lambda r, h: build_assistant(llm, r, h))
    repo, assistant = Current(0), Current(1)

    async def auth(request: Request, x_code: str = Header("")):
        if not limits.public() and hmac.compare_digest(x_code.encode("utf-8", "ignore"), code.encode()):
            space = owner
        else:
            space = accounts.space(x_code, request.url.path != "/api/due")
        if not space:
            raise HTTPException(401, "Please sign in")
        looking = request.method == "GET" or request.url.path in ("/api/due", "/api/ping")
        if space is not owner and not looking and accounts.sessions[x_code][0] == "guest":
            raise HTTPException(403, "Guest mode is view only. Create an account to make changes.")
        current.set(space)

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(ValueError)
    def invalid(_, error):
        return JSONResponse({"detail": str(error)}, 400)

    def reply_to(text):
        with current.get()[2]:
            return {"you": text, "reply": assistant.ask(text)}

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                       "img-src 'self' data: blob:; media-src blob:; frame-ancestors 'none'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.post("/api/signup")
    def signup(who: Login, request: Request):
        limits.check_invite(who.invite)
        local = not limits.public() and request.client.host in ("127.0.0.1", "::1")
        return accounts.signup(who.username, who.password, local)

    @app.post("/api/login")
    def sign_in(who: Login):
        return accounts.login(who.username, who.password)

    @app.post("/api/guest")
    def guest():
        return accounts.guest()

    @app.get("/api/config")
    def config():
        return {"guest": True, "invite": limits.public() and bool(os.getenv("INVITE_CODE", "").strip())}

    @app.post("/api/logout")
    def logout(x_code: str = Header("")):
        accounts.sessions.pop(x_code, None)
        return {}

    @app.post("/api/ping", dependencies=[Depends(auth)])
    def ping():
        return {}

    @app.post("/api/chat", dependencies=[Depends(auth)])
    def chat(message: Message):
        return reply_to(message.text)

    @app.post("/api/voice", dependencies=[Depends(auth)])
    async def voice(request: Request):
        audio = bytearray()
        async for chunk in request.stream():
            audio += chunk
            if len(audio) > 10_000_000:
                raise HTTPException(413, "Recording is too long")
        suffix = ".mp4" if "mp4" in request.headers.get("content-type", "") else ".webm"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / f"voice{suffix}"
            path.write_bytes(audio)
            from starlette.concurrency import run_in_threadpool
            text = (await run_in_threadpool(llm.transcribe, path)).strip()
            if not text:
                raise HTTPException(400, "I didn't hear anything")
            return await run_in_threadpool(reply_to, text[:2000])

    @app.get("/api/items", dependencies=[Depends(auth)])
    def items():
        made = repo.created()
        def shape(rows):
            return [dict(zip(("id", "text", "due", "amount"), r), created=made.get(r[0], "")) for r in rows]
        data = {kind: shape(repo.list(kind)) for kind in KINDS}
        data["done"] = shape(repo.finished("task"))
        return data

    @app.post("/api/items/{item_id}/reopen", dependencies=[Depends(auth)])
    def reopen(item_id: int):
        repo.reopen(item_id)
        return {}

    @app.post("/api/items", dependencies=[Depends(auth)])
    def add(item: Item):
        if item.kind not in KINDS:
            raise HTTPException(400, "Unknown type")
        due = item.due
        if item.kind == "expense" and not due:
            due = f"{datetime.now():%Y-%m-%d}"
        new_id = repo.add(item.kind, item.text, due, item.amount)
        if item.start:
            repo.set_start(new_id, item.start)
        return {"id": new_id}

    @app.post("/api/items/{item_id}/done", dependencies=[Depends(auth)])
    def done(item_id: int):
        row = repo.get(item_id)
        if repo.done(item_id) and row:
            life.repeat_task(repo, row)
        return {}

    @app.put("/api/items/{item_id}", dependencies=[Depends(auth)])
    def edit(item_id: int, item: Item):
        if not repo.get(item_id):
            raise HTTPException(404, "Not found")
        repo.update(item_id, item.text, item.due, item.amount)
        if item.start:
            repo.set_start(item_id, item.start)
        return {}

    @app.delete("/api/items/{item_id}", dependencies=[Depends(auth)])
    def delete(item_id: int):
        repo.delete(item_id)
        return {}

    @app.post("/api/undo", dependencies=[Depends(auth)])
    def undo():
        return {"ok": repo.undo()}

    @app.post("/api/due", dependencies=[Depends(auth)])
    def due():
        now, ringing = f"{datetime.now():%Y-%m-%dT%H:%M}", []
        for item_id, text, when_repeat, _ in repo.list("reminder"):
            when, _, repeat = when_repeat.partition("|")
            if when and when <= now:
                repo.advance(item_id, f"{next_due(when, repeat)}|{repeat}" if repeat else "")
                ringing.append(text)
        return ringing

    limits.install(app)
    extras.register(app, auth, repo, llm)
    secure.register(app, auth, accounts)
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app
