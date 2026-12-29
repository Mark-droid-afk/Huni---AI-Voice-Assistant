import os, random
from datetime import date, datetime
from ..domain.models import Skill

RANK = {"urgent": 0, "normal": 1, "low": 2}

def is_quiet(span: str, now: str) -> bool:
    if not span:
        return False
    start, end = span.split("-")
    return start <= now < end if start < end else now >= start or now < end

def days_left(due: str) -> str:
    days = (date.fromisoformat(due[:10]) - date.today()).days
    return "today" if days == 0 else f"in {days} days" if days > 0 else f"{-days} days overdue"

def budgets(repo) -> list[str]:
    month, lines = date.today().isoformat()[:7], []
    saved = [f"{r[1]}:{r[3]}" for r in repo.list("budget")]
    for part in saved or filter(None, os.getenv("BUDGETS", "").split(",")):
        name, limit = part.split(":")
        spent = sum(r[3] for r in repo.list("expense")
                    if r[2].startswith(month) and r[1].lower().startswith(name.strip().lower() + ":"))
        lines.append(f"{name.strip()}: ₱{spent:,.0f} of ₱{float(limit):,.0f}" + (" (over)" if spent > float(limit) else ""))
    return lines

def tasks(repo) -> list:
    return sorted(repo.list("task"), key=lambda r: RANK.get(r[1].split("]")[0].strip("["), 1))

def install(assistant, repo):
    def task(text, due, priority):
        priority = priority if priority in RANK else "normal"
        return f"Saved #{repo.add('task', f'[{priority}] {text}', due)}"

    def expense(item, amount, category):
        repo.add("expense", f"{category.lower()}: {item}", date.today().isoformat(), amount)
        return "Logged. " + "; ".join(budgets(repo))

    def goal(name, target):
        repo.add("goal", name, "", target)
        return "Goal saved."

    def save_money(goal_name, amount):
        for item_id, text, _, _ in repo.list("goal"):
            if text.lower() == goal_name.lower():
                repo.add("saving", text, date.today().isoformat(), amount)
                return "Saved toward goal."
        return "No goal with that name."

    def review():
        cards = repo.list("card")
        weights = [1 + 3 * sum(m[1] == str(c[0]) for m in repo.list("miss")) for c in cards]
        return str(random.choices(cards, weights)[0][:2]) if cards else "No flashcards."

    def missed(card_id):
        repo.add("miss", str(int(card_id)))
        return "Will repeat it more often."

    new = [Skill("add_task", "Add a to-do", task,
                 {"text": "what", "due": "YYYY-MM-DDTHH:MM or empty", "priority": "urgent, normal or low"}),
           Skill("log_expense", "Record spending in pesos", expense,
                 {"item": "what", "amount": "number", "category": "food, fare, school or other"}),
           Skill("add_goal", "Create a savings goal", goal, {"name": "goal", "target": "number"}),
           Skill("add_savings", "Add money to a goal", save_money, {"goal_name": "goal", "amount": "number"}),
           Skill("review_card", "Get a flashcard (id, question|answer). Ask the question only.", review),
           Skill("missed_card", "Mark a flashcard answered wrong", missed, {"card_id": "id"})]
    assistant.skills.update({s.name: s for s in new})

