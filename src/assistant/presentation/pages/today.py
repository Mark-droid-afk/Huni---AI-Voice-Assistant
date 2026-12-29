from datetime import datetime
from pathlib import Path
from PyQt6.QtGui import QPdfWriter, QTextDocument
from PyQt6.QtWidgets import *
from .base import Page
from ...skills import plus

class TodayPage(Page):
    title, icon = "Today", "today"

    def build(self):
        self.search = QLineEdit(placeholderText="Search everything", maxLength=80)
        self.board = QTextBrowser()
        self.box.addWidget(self.search)
        self.box.addWidget(self.board, 1)
        self.search.textChanged.connect(lambda _: self.refresh())
        self.row(("Export to PDF", self.export), ("Activity log", lambda: self.show_file("activity.log")),
                 ("Past alerts", lambda: self.show_file("alerts.log")))

    def refresh(self):
        repo, query = self.repo, self.search.text().lower()
        if query:
            found = [f"{k}: {r[1]}" for k in ("task", "reminder", "note", "class", "expense", "card")
                     for r in repo.list(k) if query in r[1].lower()]
            return self.board.setPlainText("\n".join(found) or "Nothing found.")
        day = f"{datetime.now():%a}"
        parts = (
            ("Classes today", sorted(f"{r[2][4:]}  {r[1]}" for r in repo.list("class") if r[2].startswith(day))),
            ("Deadlines", [f"{r[1]}: {plus.days_left(r[2])}" for r in sorted(repo.list("reminder"), key=lambda r: r[2]) if r[2]]),
            ("To-do", [r[1] for r in plus.tasks(repo)]),
            ("Budgets", plus.budgets(repo)),
            ("Savings goals", [f"{g[1]}: ₱{sum(s[3] for s in repo.list('saving') if s[1] == g[1]):,.0f} of ₱{g[3]:,.0f}"
                               for g in repo.list("goal")]))
        self.board.setPlainText("\n\n".join(f"{t}\n" + ("\n".join(rows) or "Nothing yet.") for t, rows in parts))

    def show_file(self, name):
        path = Path(name)
        text = "\n".join(path.read_text(encoding="utf-8").splitlines()[-20:]) if path.exists() else "Nothing yet."
        QMessageBox.information(self, "History", text)

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export", "report.pdf", "PDF (*.pdf)")
        if path:
            document = QTextDocument()
            notes = "\n".join(r[1] for r in self.repo.list("note"))
            document.setPlainText(f"{self.board.toPlainText()}\n\nNotes\n{notes}")
            document.print(QPdfWriter(path))
            self.app.toast("Report saved.")
