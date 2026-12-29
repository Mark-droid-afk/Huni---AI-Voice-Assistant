import json
from datetime import date, timedelta
from pathlib import Path
from ..domain.models import Skill
from .computer import open_website
import os, shutil, subprocess

def load(name):
    path = Path(name)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

def open_custom(name):
    target = load("apps.json").get(name.lower())
    if not target:
        return "Add it to apps.json first."
    target = shutil.which(target) or target
    os.startfile(target) if hasattr(os, "startfile") else subprocess.Popen([target])
    return "Opened."

def routine(name):
    steps = load("routines.json").get(name.lower())
    if not steps:
        return f"Available: {list(load('routines.json'))}"
    for step in steps:
        open_website(step) if "." in step and not step.endswith(".exe") else open_custom(step)
    return "Routine started."

def build(repo):
    def save_cards(cards):
        pairs = [line for line in cards.splitlines() if "|" in line]
        for pair in pairs:
            repo.add("card", pair)
        return f"Saved {len(pairs)} flashcards."

    def week():
        since = (date.today() - timedelta(days=6)).isoformat()
        total = sum(r[3] for r in repo.list("expense") if r[2] >= since)
        budget = float(os.getenv("WEEKLY_BUDGET") or 0)
        warning = " You are over budget." if budget and total > budget else ""
        return f"Last 7 days: ₱{total:,.2f}.{warning}"

    return [Skill("open_my_app", "Open a user-added app", open_custom, {"name": "app name"}),
            Skill("run_routine", "Run a user-defined routine", routine, {"name": "routine name"}),
            Skill("make_flashcards", "Save flashcards (read the PDF first if given)", save_cards,
                  {"cards": "one 'question|answer' per line"}),
            Skill("list_flashcards", "Get flashcards to quiz the user one at a time",
                  lambda: str(repo.list("card")[:30])),
            Skill("expense_summary", "This week's spending and budget check", week)]
