from datetime import date, timedelta
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QWidget
from .base import Page
from ..theme import MANGO

class TodoPage(Page):
    title, icon = "To-do", "tasks"

    def build(self):
        self.items = self.list("Tasks, reminders and classes", "due")
        self.row(("Mark as done", self.finish))

    def refresh(self):
        rows = [(r[0], f"{r[1]}   {r[2].replace('T', ' ')}") for k in ("task", "reminder", "class") for r in self.repo.list(k)]
        self.fill(self.items, rows, 'Nothing yet. Say "add a task".')

    def finish(self):
        item_id = self.selected(self.items)
        if item_id is not None:
            self.app.confirm("Mark this as done?", lambda: (self.repo.done(item_id), self.refresh()))

class Chart(QWidget):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        self.setMinimumHeight(120)

    def paintEvent(self, _):
        days = [date.today() - timedelta(days=n) for n in range(6, -1, -1)]
        totals = [sum(r[3] for r in self.repo.list("expense") if r[2] == d.isoformat()) for d in days]
        painter, width, top = QPainter(self), self.width() / 7, max(totals) or 1
        for i, (day, total) in enumerate(zip(days, totals)):
            height = int(total / top * (self.height() - 45))
            x = int(i * width)
            painter.fillRect(x + 6, self.height() - 22 - height, int(width) - 12, height, QColor(MANGO))
            painter.setPen(self.palette().windowText().color())
            painter.drawText(x, self.height() - 20, int(width), 20, Qt.AlignmentFlag.AlignCenter, f"{day:%a}")
            painter.drawText(x, self.height() - 42 - height, int(width), 20, Qt.AlignmentFlag.AlignCenter, f"₱{total:,.0f}")

class SpendingPage(Page):
    title, icon = "Spending", "money"

    def build(self):
        self.items = self.list("Expenses", "amount")
        self.chart = Chart(self.repo)
        self.box.addWidget(self.chart)

    def refresh(self):
        rows = [(r[0], f"{r[2]}   {r[1]}   ₱{r[3]:,.2f}") for r in reversed(self.repo.list("expense"))]
        self.fill(self.items, rows, 'Say "I spent 50 on fare".')
        self.chart.update()

class NotesPage(Page):
    title, icon = "Notes", "notes"

    def build(self):
        self.notes = self.list("Notes")
        self.facts = self.list("What the assistant remembers about you")

    def refresh(self):
        for widget, kind in ((self.notes, "note"), (self.facts, "fact")):
            self.fill(widget, [(r[0], r[1]) for r in self.repo.list(kind)], f"No {kind}s yet.")
