import threading
from datetime import datetime
from ..domain.models import Skill

def build(repo, notify):
    def add(kind):
        return lambda text, due: f"Saved #{repo.add(kind, text, due)}"

    def show(kind):
        return lambda: str(repo.list(kind) or "Nothing saved.")

    def timer(minutes, label):
        t = threading.Timer(float(minutes) * 60, notify, [f"Time's up: {label}"])
        t.daemon = True
        t.start()
        return "Timer started."

    def pomodoro():
        timer(25, "focus done, take a break")
        return timer(30, "break over")

    def alarm(time, label):
        now = datetime.now()
        at = datetime.combine(now.date(), datetime.strptime(time, "%H:%M").time())
        return timer(((at - now).total_seconds() % 86400) / 60, label)

    def expense(item, amount):
        repo.add("expense", item, datetime.now().date().isoformat(), float(amount))
        return f"Logged ₱{float(amount):,.2f}"

    def expenses():
        rows = repo.list("expense")
        return f"Total ₱{sum(r[3] for r in rows):,.2f}: {rows}"

    when = {"text": "what", "due": "YYYY-MM-DDTHH:MM, or empty"}
    skills = [Skill("add_task", "Add a to-do", add("task"), when),
              Skill("add_reminder", "Save a reminder or deadline", add("reminder"), when),
              Skill("list_tasks", "List to-dos", show("task")),
              Skill("list_reminders", "List reminders and deadlines", show("reminder")),
              Skill("complete_item", "Mark a task or reminder done",
                    lambda item_id: "Done" if repo.done(int(item_id)) else "Not found", {"item_id": "id number"}),
              Skill("set_timer", "Start a timer", timer, {"minutes": "number", "label": "name"}),
              Skill("set_alarm", "Set an alarm", alarm, {"time": "HH:MM 24-hour", "label": "name"}),
              Skill("pomodoro", "Start a 25+5 Pomodoro", pomodoro),
              Skill("log_expense", "Record spending in pesos", expense, {"item": "what", "amount": "number"}),
              Skill("list_expenses", "Show spending and total", expenses)]
    return skills
