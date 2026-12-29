import unittest
from assistant.application.assistant import Assistant
from assistant.infrastructure.database import SqliteRepository
from assistant.skills import productivity, web

class FakeLLM:
    def __init__(self):
        self.replies = [("", [("1", "add_task", {"text": "review", "due": ""})]), ("Added.", [])]

    def chat(self, messages, tools):
        return self.replies.pop(0)

class CoreTests(unittest.TestCase):
    def test_tool_call_saves_task(self):
        repo = SqliteRepository(":memory:")
        assistant = Assistant(FakeLLM(), productivity.build(repo, print))
        self.assertEqual(assistant.ask("add review"), "Added.")
        self.assertEqual(repo.list("task")[0][1], "review")

    def test_calculator(self):
        self.assertEqual(web.calculate("12*(3+4)"), "84")
        with self.assertRaises(ValueError):
            web.calculate("__import__('os')")

if __name__ == "__main__":
    unittest.main()

class SafetyTests(unittest.TestCase):
    def test_validation_and_injection(self):
        from assistant.domain.validation import check
        with self.assertRaises(ValueError):
            check("name", "Mark123!")
        repo = SqliteRepository(":memory:")
        repo.add("note", "'; DROP TABLE items;--")
        self.assertEqual(len(repo.list("note")), 1)
        repo.undo()
        self.assertEqual(repo.list("note"), [])

class V4Tests(unittest.TestCase):
    def test_skills(self):
        import os, tempfile
        from assistant.skills import plus
        repo = SqliteRepository(":memory:")
        assistant = Assistant(None, productivity.build(repo, print))
        plus.install(assistant, repo)
        os.environ["BUDGETS"] = "food:100"
        self.assertIn("over", assistant._run("log_expense", {"item": "lunch", "amount": "150", "category": "food"}))
        assistant._run("add_task", {"text": "later", "due": "", "priority": "low"})
        assistant._run("add_task", {"text": "now", "due": "", "priority": "urgent"})
        self.assertIn("now", plus.tasks(repo)[0][1])
        self.assertTrue(plus.is_quiet("22:00-06:00", "23:30"))
        self.assertFalse(plus.is_quiet("22:00-06:00", "12:00"))

    def test_repeat(self):
        from datetime import datetime
        from assistant.skills.reminders import next_due
        self.assertGreater(next_due("2020-01-31T09:00", "monthly"), datetime.now().strftime("%Y-%m-%dT%H:%M"))
