from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import *
from ..widgets import button

class Page(QWidget):
    title = icon = ""

    def __init__(self, app):
        super().__init__()
        self.app, self.repo = app, app.repo
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(24, 20, 24, 20)
        self.box.addWidget(QLabel(self.title, objectName="title"))
        self.build()

    def build(self): ...
    def refresh(self): ...

    def row(self, *actions):
        line = QHBoxLayout()
        for label, action in actions:
            line.addWidget(button(label, action))
        self.box.addLayout(line)

    def list(self, name, edit_field=None):
        widget = QListWidget(wordWrap=True)
        widget.setAccessibleName(name)
        self.box.addWidget(widget, 1)
        self.row(("Edit", lambda: self.edit(widget, edit_field)), ("Delete", lambda: self.delete(widget)),
                 ("Undo", self.undo))
        return widget

    def fill(self, widget, rows, empty):
        widget.clear()
        for item_id, label in rows:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, item_id)
            widget.addItem(item)
        if not rows:
            widget.addItem(empty)

    def selected(self, widget):
        item = widget.currentItem()
        item_id = item.data(Qt.ItemDataRole.UserRole) if item else None
        if item_id is None:
            self.app.toast("Select an item first.")
        return item_id

    def edit(self, widget, field):
        item_id = self.selected(widget)
        if item_id is None:
            return
        _, text, due, amount = self.repo.get(item_id)
        text, ok = QInputDialog.getText(self, "Edit", "Text", text=text)
        if ok and field == "amount":
            amount, ok = QInputDialog.getText(self, "Edit", "Amount", text=str(amount))
        elif ok and field == "due":
            due, ok = QInputDialog.getText(self, "Edit", "Date (2027-01-05T09:00)", text=due)
        if ok:
            try:
                self.repo.update(item_id, text, due, amount)
                self.refresh()
            except ValueError as error:
                self.app.toast(str(error))

    def delete(self, widget):
        item_id = self.selected(widget)
        if item_id is not None:
            self.app.confirm("Delete this item?", lambda: (self.repo.delete(item_id), self.refresh()))

    def undo(self):
        self.app.toast("Undone." if self.repo.undo() else "Nothing to undo.")
        self.refresh()
