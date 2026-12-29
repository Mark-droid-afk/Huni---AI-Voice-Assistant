import logging, os, threading
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import set_key
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *
from . import security
from .theme import UBE, icon, stylesheet
from .widgets import Confirm, animate, fade
from .pages.talk import TalkPage
from .pages.today import TodayPage
from .pages.lists import TodoPage, SpendingPage, NotesPage
from .pages.settings import SettingsPage
from ..application.permissions import guard
from ..domain.validation import check
from ..skills import plus
from ..skills.reminders import next_due

LOGO = Path(__file__).parent.parent / "web" / "static" / "logo.png"

class Bridge(QObject):
    say = pyqtSignal(str, str)
    ask = pyqtSignal(str, object)
    toast = pyqtSignal(str)
    alert = pyqtSignal(str)
    state = pyqtSignal(str)
    hotkey = pyqtSignal()

class Window(QWidget):
    tray = None

    def __init__(self, assistant, speech):
        super().__init__()
        self.assistant, self.speech, self.repo, self.bridge = assistant, speech, assistant.repo, Bridge()
        self.setWindowTitle("Huni")
        self.setWindowIcon(QIcon(str(LOGO)))
        self.resize(860, 680)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        side = QFrame(objectName="side")
        nav = QVBoxLayout(side)
        self.stack = QStackedWidget()
        root.addWidget(side)
        root.addWidget(self.stack, 1)
        self.pages, self.buttons = [], []
        for n, kind in enumerate((TodayPage, TalkPage, TodoPage, SpendingPage, NotesPage, SettingsPage)):
            page = kind(self)
            scroll = QScrollArea(widgetResizable=True, frameShape=QFrame.Shape.NoFrame)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            b = QPushButton(icon(page.icon), "  " + page.title, checkable=True, autoExclusive=True)
            b.setToolTip(f"Ctrl+{n + 1}")
            b.clicked.connect(lambda _, i=n: self.go(i))
            QShortcut(QKeySequence(f"Ctrl+{n + 1}"), self, activated=lambda i=n: self.go(i))
            nav.addWidget(b)
            self.pages.append(page)
            self.buttons.append(b)
        nav.addStretch()
        self.talk = self.pages[1]
        self.bridge.say.connect(self.talk.say)
        self.bridge.state.connect(self.talk.set_state)
        self.bridge.hotkey.connect(lambda: self.talk.talk())
        self.bridge.toast.connect(self.toast)
        self.bridge.alert.connect(self.notify)
        self.bridge.ask.connect(lambda text, done: (self.showNormal(), Confirm(self, text, done)))
        assistant.skills = guard(assistant.skills, self.ask)
        assistant.alerts[0] = self.bridge.alert.emit
        timer = QTimer(self)
        timer.timeout.connect(self.ring)
        timer.start(15000)
        QTimer.singleShot(800, self.ring)
        self.go(0)

    def ask(self, text):
        """Called from the worker thread; waits for the person's answer."""
        answer, event = [False], threading.Event()
        def done(yes):
            answer[0] = yes
            event.set()
        self.bridge.ask.emit(text, done)
        event.wait(60)
        return answer[0]

    def confirm(self, text, action):
        Confirm(self, text, lambda yes: yes and (action(), self.pages[self.stack.currentIndex()].refresh()))

    def go(self, index):
        self.pages[index].refresh()
        self.buttons[index].setChecked(True)
        self.stack.setCurrentIndex(index)
        fade(self.stack.currentWidget())

    def store(self, key, value):
        set_key(".env", key, value)
        os.environ[key] = value

    def apply_theme(self):
        QApplication.instance().setStyleSheet(stylesheet(os.getenv("THEME") or "light", int(os.getenv("TEXT_SIZE") or 14)))

    def toast(self, text):
        if text.startswith("That didn't"):
            logging.error(text)
        label = QLabel(text, self, objectName="toast", wordWrap=True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setFixedWidth(320)
        label.adjustSize()
        x = self.width() - 340
        label.show()
        animate(label, b"pos", QPoint(x, -80), QPoint(x, 18), 320)
        QTimer.singleShot(6000, label.deleteLater)

    def ring(self):
        now = datetime.now().strftime("%Y-%m-%dT%H:%M")
        for item_id, text, due, _ in self.repo.list("reminder"):
            when, _, repeat = due.partition("|")
            if when and when <= now:
                self.repo.advance(item_id, f"{next_due(when, repeat)}|{repeat}" if repeat else "")
                self.notify(text)

    def notify(self, text):
        with open("alerts.log", "a", encoding="utf-8") as log:
            log.write(f"{datetime.now():%m-%d %H:%M}  {text}\n")
        if plus.is_quiet(os.getenv("QUIET", ""), f"{datetime.now():%H:%M}"):
            return
        QApplication.beep()
        if self.tray:
            self.tray.showMessage("Voice Assistant", text, icon("talk", UBE), 10000)
        popup = QMessageBox(self)
        popup.setWindowTitle("Reminder")
        popup.setText(text)
        popup.setTextFormat(Qt.TextFormat.PlainText)
        snooze = popup.addButton("Snooze 10 min", QMessageBox.ButtonRole.ActionRole)
        popup.setEscapeButton(popup.addButton("Done", QMessageBox.ButtonRole.AcceptRole))
        def clicked(button):
            if button is snooze:
                self.repo.add("reminder", text, (datetime.now() + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M"))
        popup.buttonClicked.connect(clicked)
        popup.open()

    def welcome(self):
        name, ok = QInputDialog.getText(self, "Welcome", "What's your name?")
        if ok and name:
            try:
                self.repo.add("fact", "The user's name is " + check("name", name))
            except ValueError as error:
                self.toast(str(error))
                return self.welcome()
        self.toast("Add your Groq API key in Settings, then restart.")
        self.go(5)

def run(assistant, speech):
    logging.basicConfig(filename="errors.log", format="%(asctime)s %(message)s")
    app = QApplication([])
    if not security.unlock():
        return
    window = Window(assistant, speech)
    window.apply_theme()
    if QSystemTrayIcon.isSystemTrayAvailable():
        app.setQuitOnLastWindowClosed(False)
        window.tray = QSystemTrayIcon(QIcon(str(LOGO)), app)
        menu = QMenu()
        menu.addAction("Open", lambda: security.unlock() and window.showNormal())
        menu.addAction("Quit", app.quit)
        window.tray.setContextMenu(menu)
        window.tray.show()
    try:
        from pynput import keyboard
        keyboard.GlobalHotKeys({"<ctrl>+<alt>+<space>": window.bridge.hotkey.emit}).start()
    except Exception:
        pass
    window.show()
    if not os.getenv("GROQ_API_KEY"):
        QTimer.singleShot(500, window.welcome)
    app.exec()
