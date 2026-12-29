from datetime import datetime
from pathlib import Path
from ..domain.models import Skill
from .computer import FOLDERS

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def build(repo):
    def remind(text, due, repeat):
        repeat = repeat if repeat in ("daily", "weekly", "monthly") and due else ""
        return f"Saved #{repo.add('reminder', text, due + ('|' + repeat if repeat else ''))}"

    def add_class(subject, day, time):
        repo.add("class", subject, f"{day[:3].title()} {time}")
        return "Class saved."

    def next_class():
        now = datetime.now()
        def wait(row):
            day, time = row[2].split()
            hour, minute = map(int, time.split(":"))
            return ((DAYS.index(day) - now.weekday()) * 1440 + (hour - now.hour) * 60 + minute - now.minute) % 10080
        rows = repo.list("class")
        return str(min(rows, key=wait)[1:3]) if rows else "No classes saved."

    def search_files(words):
        hits = []
        for folder in FOLDERS:
            for path in (Path.home() / folder).rglob("*"):
                if path.suffix.lower() not in (".txt", ".md", ".pdf") or path.stat().st_size > 2_000_000:
                    continue
                try:
                    if path.suffix.lower() == ".pdf":
                        from pypdf import PdfReader
                        text = " ".join(p.extract_text() or "" for p in PdfReader(path).pages[:20])
                    else:
                        text = path.read_text(errors="ignore")
                except Exception:
                    continue
                at = text.lower().find(words.lower())
                if at >= 0:
                    hits.append(f"{path.name}: {text[max(at - 300, 0):at + 700]}")
                if len(hits) == 4:
                    return "\n".join(hits)
        return "\n".join(hits) or "No matches."

    return [Skill("add_reminder", "Save a reminder or deadline", remind,
                  {"text": "what", "due": "YYYY-MM-DDTHH:MM or empty", "repeat": "daily, weekly, monthly or empty"}),
            Skill("add_class", "Add a weekly class", add_class, {"subject": "name", "day": "Mon-Sun", "time": "HH:MM"}),
            Skill("next_class", "Tell the next class", next_class),
            Skill("add_note", "Save a note", lambda text: f"Saved #{repo.add('note', text)}", {"text": "note"}),
            Skill("search_notes", "List saved notes", lambda: str(repo.list("note"))),
            Skill("remember", "Remember a preference the user asks you to", lambda fact: f"Saved #{repo.add('fact', fact)}",
                  {"fact": "preference"}),
            Skill("search_in_files", "Search inside the user's PDFs and text files", search_files,
                  {"words": "keyword or phrase"})]
