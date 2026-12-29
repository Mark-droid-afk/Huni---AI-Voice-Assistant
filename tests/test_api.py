import os, unittest
os.environ["HUNI_CODE"] = "test-code-123"
from fastapi.testclient import TestClient
from assistant.web.api import create_app
from assistant.infrastructure.database import SqliteRepository

class FakeLLM:
    def chat(self, messages, tools):
        return "Kumusta!", []

class History:
    def load(self): return []
    def save(self, messages): pass

class ApiTests(unittest.TestCase):
    def test_flow(self):
        client = TestClient(create_app(FakeLLM(), SqliteRepository(":memory:"), History()))
        head = {"X-Code": "test-code-123"}
        self.assertEqual(client.get("/api/items").status_code, 401)
        self.assertEqual(client.post("/api/chat", json={"text": "hi"}, headers=head).json()["reply"], "Kumusta!")
        client.post("/api/items", json={"kind": "reminder", "text": "x", "due": "2000-01-01T00:00"}, headers=head)
        self.assertEqual(client.post("/api/due", headers=head).json(), ["x"])
        bad = client.post("/api/items", json={"kind": "expense", "text": "y", "amount": -5}, headers=head)
        self.assertEqual(bad.status_code, 400)
        for path in ("/", "/app.js", "/logo.png"):
            self.assertEqual(client.get(path).status_code, 200)

if __name__ == "__main__":
    unittest.main()

class ExtraTests(unittest.TestCase):
    def test_backup_restore(self):
        repo = SqliteRepository(":memory:")
        client = TestClient(create_app(FakeLLM(), repo, History()))
        head = {"X-Code": "test-code-123"}
        client.post("/api/items", json={"kind": "task", "text": "a", "start": "2027-01-02"}, headers=head)
        saved = client.get("/api/backup", headers=head).content
        repo.delete(1)
        self.assertEqual(client.post("/api/restore", content=saved, headers=head).status_code, 200)
        self.assertEqual(client.get("/api/items", headers=head).json()["task"][0]["created"], "2027-01-02")
        self.assertEqual(client.post("/api/restore", content=b"junk", headers=head).status_code, 400)

class LifeTests(unittest.TestCase):
    def test_repeat_and_lists(self):
        repo = SqliteRepository(":memory:")
        client = TestClient(create_app(FakeLLM(), repo, History()))
        head = {"X-Code": "test-code-123"}
        client.post("/api/items", json={"kind": "task", "text": "[normal] #weekly laundry", "due": "2030-01-01"}, headers=head)
        client.post("/api/items/1/done", headers=head)
        self.assertEqual(repo.list("task")[0][2], "2030-01-08")
        client.post("/api/items", json={"kind": "grocery", "text": "rice"}, headers=head)
        self.assertEqual(client.get("/api/items", headers=head).json()["grocery"][0]["text"], "rice")

class AccountTests(unittest.TestCase):
    def test_accounts_are_separate_and_safe(self):
        import tempfile
        old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        try:
            client = TestClient(create_app(FakeLLM(), SqliteRepository(":memory:"), History()))
            def token(path, **body):
                return {"X-Code": client.post("/api/" + path, json=body or None).json()["token"]}
            a, b = token("signup", username="mark", password="secret123"), token("guest")
            client.post("/api/items", json={"kind": "note", "text": "private"}, headers=a)
            self.assertNotIn("private", str(client.get("/api/items", headers=b).json()))
            self.assertEqual(client.post("/api/items", json={"kind": "note", "text": "<script>"}, headers=a).status_code, 400)
            self.assertEqual(client.post("/api/login", json={"username": "mark", "password": "nope"}).status_code, 400)
            client.post("/api/logout", headers=a)
            self.assertEqual(client.get("/api/items", headers=a).status_code, 401)
        finally:
            os.chdir(old)

class UploadTests(unittest.TestCase):
    def test_upload_text_file(self):
        client = TestClient(create_app(FakeLLM(), SqliteRepository(":memory:"), History()))
        head = {"X-Code": "test-code-123"}
        ok = client.post("/api/upload?name=a.txt", content=b"exam on Friday", headers=head)
        self.assertEqual(ok.json()["reply"], "Kumusta!")
        self.assertEqual(client.post("/api/upload?name=a.exe", content=b"x", headers=head).status_code, 400)

class SmartTests(unittest.TestCase):
    def test_document_search_and_plan(self):
        from assistant.skills import life
        class Planner(FakeLLM):
            def chat(self, messages, tools):
                return '[{"text": "Review", "due": "2027-01-05"}]', []
        repo = SqliteRepository(":memory:")
        client = TestClient(create_app(Planner(), repo, History()))
        head = {"X-Code": "test-code-123"}
        client.post("/api/docs?name=syllabus.txt", content=b"<b>The final exam is on Friday</b>", headers=head)
        search = next(s for s in life.build(repo) if s.name == "search_documents")
        self.assertIn("exam", search.run(question="when is the exam"))
        self.assertEqual(client.post("/api/plan", json={"text": "pass finals"}, headers=head).json()[0]["text"], "Review")

class SecureTests(unittest.TestCase):
    def test_passkey_push_and_devices(self):
        import tempfile
        from assistant.web import secure
        self.assertTrue(secure.allowed_push("https://fcm.googleapis.com/x"))
        self.assertFalse(secure.allowed_push("https://127.0.0.1/x"))
        self.assertIn("Known devices", secure.device_skill("missing.json").run(name="lamp", action="on"))
        old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        try:
            client = TestClient(create_app(FakeLLM(), SqliteRepository(":memory:"), History()))
            token = client.post("/api/signup", json={"username": "mark", "password": "secret123"}).json()["token"]
            head = {"X-Code": token}
            self.assertIn("challenge", client.post("/api/passkey/new", headers=head).json()["options"])
            self.assertEqual(client.post("/api/passkey/finish", json={"ticket": "no", "credential": {"id": "x"}}).status_code, 400)
            self.assertTrue(client.get("/api/push/key", headers=head).json()["key"])
        finally:
            os.chdir(old)

class OnlineTests(unittest.TestCase):
    def test_public_rules(self):
        import tempfile
        old = os.getcwd()
        os.chdir(tempfile.mkdtemp())
        os.environ.update(PUBLIC="1", INVITE_CODE="invite-me-123")
        try:
            client = TestClient(create_app(FakeLLM(), SqliteRepository(":memory:"), History()))
            guest = {"X-Code": client.post("/api/guest").json()["token"]}
            self.assertTrue(client.get("/api/items", headers=guest).json()["task"])
            self.assertEqual(client.post("/api/items", json={"kind": "note", "text": "x"}, headers=guest).status_code, 403)
            self.assertEqual(client.post("/api/chat", json={"text": "hi"}, headers=guest).status_code, 403)
            self.assertEqual(client.get("/api/items", headers={"X-Code": "test-code-123"}).status_code, 401)
            who = {"username": "mark", "password": "secret123"}
            self.assertEqual(client.post("/api/signup", json=who).status_code, 400)
            self.assertEqual(client.post("/api/signup", json={**who, "invite": "invite-me-123"}).status_code, 200)
            codes = [client.post("/api/login", json=who).status_code for _ in range(12)]
            self.assertIn(429, codes)
        finally:
            os.environ.pop("PUBLIC"), os.environ.pop("INVITE_CODE")
            os.chdir(old)
