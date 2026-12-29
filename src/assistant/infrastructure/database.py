import sqlite3, threading
from ..domain.validation import check, clean

class SqliteRepository:
    def __init__(self, path="assistant.db"):
        self.lock, self.history = threading.RLock(), []
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, kind TEXT,"
                        " text TEXT, due TEXT, amount REAL, done INTEGER DEFAULT 0)")

        self.db.execute("CREATE TABLE IF NOT EXISTS meta(id INTEGER PRIMARY KEY, created TEXT)")

    def created(self):
        return dict(self._run("SELECT id,created FROM meta").fetchall())

    def set_start(self, item_id, date):
        self._run("INSERT OR REPLACE INTO meta VALUES(?,?)", (item_id, check("due", date)[:10]))

    def finished(self, kind):
        return self._run("SELECT id,text,due,amount FROM items WHERE kind=? AND done=1", (kind,)).fetchall()

    def reopen(self, item_id):
        self._run("UPDATE items SET done=0 WHERE id=?", (item_id,))

    def _run(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args)

    def _row(self, item_id):
        return self._run("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()

    def get(self, item_id):
        row = self._row(item_id)
        return row and row[:1] + row[2:5]  # id, text, due, amount

    def advance(self, item_id, due=""):
        """Move or close a fired reminder without touching undo history."""
        sql = "UPDATE items SET due=? WHERE id=?" if due else "UPDATE items SET done=1 WHERE ?<>'' AND id=?"
        self._run(sql, (due or "x", item_id))

    def add(self, kind, text, due="", amount=0):
        values = (kind, clean(text), check("due", due.replace(" ", "T") if due[:1].isdigit() else due),
                  float(check("amount", amount)))
        new_id = self._run("INSERT INTO items(kind,text,due,amount) VALUES(?,?,?,?)", values).lastrowid
        self._run("INSERT OR REPLACE INTO meta VALUES(?, date('now','localtime'))", (new_id,))
        self.history.append((new_id, None))
        return new_id

    def list(self, kind):
        return self._run("SELECT id,text,due,amount FROM items WHERE kind=? AND done=0", (kind,)).fetchall()

    def update(self, item_id, text, due, amount):
        values = (clean(text), check("due", due), float(check("amount", amount)), item_id)
        self.history.append((item_id, self._row(item_id)))
        self._run("UPDATE items SET text=?, due=?, amount=? WHERE id=?", values)

    def done(self, item_id):
        old = self._row(item_id)
        if old:
            self.history.append((item_id, old))
        return self._run("UPDATE items SET done=1 WHERE id=?", (item_id,)).rowcount > 0

    def delete(self, item_id):
        self.history.append((item_id, self._row(item_id)))
        self._run("DELETE FROM items WHERE id=?", (item_id,))

    def undo(self):
        if not self.history:
            return False
        item_id, old = self.history.pop()
        self._run("DELETE FROM items WHERE id=?", (item_id,))
        if old:
            self._run("INSERT INTO items VALUES(?,?,?,?,?,?)", old)
        return True

    def backup(self, path):
        with self.lock:
            target = sqlite3.connect(path)
            self.db.backup(target)
            target.close()

    def restore(self, path):
        with self.lock:
            source = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            try:
                source.execute("SELECT id,kind,text,due,amount,done FROM items LIMIT 1")
                source.backup(self.db)
                self.db.execute("CREATE TABLE IF NOT EXISTS meta(id INTEGER PRIMARY KEY, created TEXT)")
            finally:
                source.close()
