"""Accounts, guest sessions and a separate database for each person."""
import contextvars, hashlib, hmac, os, re, secrets, sqlite3, threading, time
from datetime import date, timedelta
from pathlib import Path
from ..infrastructure.database import SqliteRepository
from ..infrastructure.history import JsonHistory
from .secure import device_skill

IDLE = 20 * 60
current = contextvars.ContextVar("space")

class Current:
    """Forwards to the signed-in person's repository or assistant."""
    def __init__(self, index):
        self.index = index
    def __getattr__(self, name):
        return getattr(current.get()[self.index], name)

def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 300_000)

class Accounts:
    def __init__(self, make_assistant, folder="data"):
        self.make, self.folder = make_assistant, Path(folder)
        self.sessions, self.spaces, self.fails, self.lock = {}, {}, {}, threading.RLock()

    def _db(self):
        self.folder.mkdir(exist_ok=True)
        db = sqlite3.connect(self.folder / "users.db")
        db.execute("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt BLOB, hash BLOB, file TEXT)")
        return db

    def signup(self, username, password, local):
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,19}", username):
            raise ValueError("Username: 3 to 20 small letters, numbers or _, starting with a letter.")
        if not (8 <= len(password) <= 100 and re.search("[A-Za-z]", password) and re.search(r"\d", password)):
            raise ValueError("Password: at least 8 characters with a letter and a number.")
        with self.lock:
            db, salt = self._db(), os.urandom(16)
            try:
                first = local and not db.execute("SELECT 1 FROM users").fetchone()
                path = "assistant.db" if first else str(self.folder / f"{username}.db")
                with db:
                    db.execute("INSERT INTO users VALUES(?,?,?,?)", (username, salt, digest(password, salt), path))
            except sqlite3.IntegrityError:
                raise ValueError("That username is taken.")
            finally:
                db.close()
        return self.login(username, password)

    def login(self, username, password):
        count, since = self.fails.get(username, (0, 0))
        if count >= 5 and time.time() - since < 300:
            raise ValueError("Too many tries. Wait 5 minutes.")
        db = self._db()
        row = db.execute("SELECT salt,hash,file FROM users WHERE name=?", (username,)).fetchone()
        db.close()
        if not row or not hmac.compare_digest(digest(password[:100], row[0]), row[1]):
            self.fails[username] = (count + 1 if time.time() - since < 300 else 1, time.time())
            raise ValueError("Wrong username or password.")
        self.fails.pop(username, None)
        return self.open(username, row[2])

    def open(self, username, file):
        with self.lock:
            if username not in self.spaces:
                repo = SqliteRepository(file)
                assistant = self.make(repo, JsonHistory(self.folder / f"{username}.json"))
                if file == "assistant.db":  # only the owner may control devices
                    device = device_skill()
                    assistant.skills[device.name] = device
                self.spaces[username] = (repo, assistant, threading.Lock())
        return self._session(username, self.spaces[username])

    def guest(self):
        with self.lock:
            self.clean()
            if sum(s[0] == "guest" for s in self.sessions.values()) >= 20:
                raise ValueError("Too many guests right now.")
        repo = SqliteRepository(":memory:")
        day = f"{date.today()}"
        soon = f"{date.today() + timedelta(days=2)}"
        for kind, text, due, amount in (("task", "[urgent] Submit the project report", soon, 0), ("task", "[normal] Clean the room", "", 0),
                ("reminder", "Pay the internet bill", f"{soon}T09:00", 0), ("expense", "fare: jeepney", day, 26),
                ("expense", "food: lunch", day, 95), ("note", "Huni turns what you say into tasks and reminders", day, 0),
                ("grocery", "rice x2", "", 110)):
            repo.add(kind, text, due, amount)
        return self._session("guest", (repo, self.make(repo, None), threading.Lock()))

    def _session(self, name, space):
        token = secrets.token_urlsafe(32)
        self.sessions[token] = [name, space, time.time()]
        return {"token": token, "user": name}

    def clean(self):
        for token, session in list(self.sessions.items()):
            if time.time() - session[2] > IDLE:
                self.sessions.pop(token, None)

    def space(self, token, touch):
        self.clean()
        session = self.sessions.get(token)
        if session and touch:
            session[2] = time.time()
        return session and session[1]
