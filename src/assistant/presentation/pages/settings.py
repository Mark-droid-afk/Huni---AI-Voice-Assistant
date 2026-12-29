import os, sys
from pathlib import Path
from PyQt6.QtWidgets import *
from .base import Page
from ..security import make_pin
from ...domain.validation import RULES, check

RULES["QUIET"] = (r"(([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d)?", "Quiet hours look like 22:00-06:00.")
RULES["BUDGETS"] = (r"([a-z]{1,20}:\d{1,8}(,[a-z]{1,20}:\d{1,8})*)?", "Budgets look like food:2000,fare:800.")
FIELDS = (("GROQ_API_KEY", "Groq API key"), ("VOICE", "Voice, e.g. fil-PH-AngeloNeural"), ("CITY_LAT", "City latitude"),
          ("CITY_LON", "City longitude"), ("WEEKLY_BUDGET", "Weekly budget in pesos"),
          ("QUIET", "Quiet hours, e.g. 22:00-06:00"), ("BUDGETS", "Monthly budgets, e.g. food:2000,fare:800"))

class SettingsPage(Page):
    title, icon = "Settings", "settings"

    def build(self):
        self.theme, self.size = QComboBox(), QComboBox()
        self.theme.addItems(["light", "dark", "contrast"])
        self.size.addItems(["14", "17", "20"])
        self.theme.setCurrentText(os.getenv("THEME") or "light")
        self.size.setCurrentText(os.getenv("TEXT_SIZE") or "14")
        for label, combo, key in (("Color theme", self.theme, "THEME"), ("Text size", self.size, "TEXT_SIZE")):
            self.box.addWidget(QLabel(label))
            self.box.addWidget(combo)
            combo.setAccessibleName(label)
            combo.currentTextChanged.connect(lambda value, k=key: (self.app.store(k, value), self.app.apply_theme()))
        self.fields = {}
        for key, label in FIELDS:
            field = self.fields[key] = QLineEdit(os.getenv(key, ""), maxLength=250)
            field.setAccessibleName(label)
            if key == "GROQ_API_KEY":
                field.setEchoMode(QLineEdit.EchoMode.Password)
            self.box.addWidget(QLabel(label))
            self.box.addWidget(field)
        self.row(("Save settings", self.save))
        private = QCheckBox("Privacy: block screen, clipboard and files")
        private.setChecked(os.getenv("PRIVACY") == "1")
        private.toggled.connect(lambda on: self.app.store("PRIVACY", "1" if on else "0"))
        self.box.addWidget(private)
        self.row(("Set or remove PIN", self.pin), ("Clear chat history", self.clear))
        self.row(("Back up data", self.backup), ("Restore backup", self.restore))
        self.row(("Start with Windows", self.autostart))
        self.box.addStretch()

    def save(self):
        try:
            values = {key: check(key, field.text()) for key, field in self.fields.items()}
        except ValueError as error:
            return self.app.toast(str(error))
        for key, value in values.items():
            self.app.store(key, value)
        self.app.toast("Saved. Restart if you changed the API key.")

    def pin(self):
        pin, ok = QInputDialog.getText(self, "PIN", "4 to 8 digits, empty removes it", QLineEdit.EchoMode.Password)
        if ok:
            try:
                self.app.store("PIN_HASH", make_pin(pin) if pin else "")
                self.app.toast("PIN saved." if pin else "PIN removed.")
            except ValueError as error:
                self.app.toast(str(error))

    def clear(self):
        self.app.confirm("Delete all chat history?", lambda: (self.app.assistant.forget(), self.app.talk.chat.clear()))

    def backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Back up", "assistant-backup.db", "Database (*.db)")
        if path and Path(path).resolve() != Path("assistant.db").resolve():
            self.repo.backup(path)
            self.app.toast("Backup saved.")

    def restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Restore", "", "Database (*.db)")
        def go():
            try:
                self.repo.restore(path)
                self.app.toast("Backup restored.")
            except Exception:
                self.app.toast("That file is not a valid backup.")
        if path:
            self.app.confirm("Replace all data with this backup?", go)

    def autostart(self):
        if os.name != "nt":
            return self.app.toast("Windows only.")
        target = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/voice-assistant.bat"
        python = Path(sys.executable).with_name("pythonw.exe")
        self.app.confirm("Start when Windows starts?", lambda: target.write_text(
            f'@cd /d "{Path.cwd()}"\n@start "" "{python}" -m assistant.main\n'))
