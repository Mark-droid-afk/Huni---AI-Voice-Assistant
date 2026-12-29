import json
from pathlib import Path

class JsonHistory:
    def __init__(self, path="history.json"):
        self.path = Path(path)

    def load(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def save(self, messages):
        self.path.write_text(json.dumps(messages), encoding="utf-8")
