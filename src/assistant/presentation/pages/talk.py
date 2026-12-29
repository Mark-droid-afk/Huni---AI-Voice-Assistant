import threading
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import *
from .base import Page
from ..widgets import Orb, button
from ..theme import UBE

HINT = "Tap the circle and speak, or type below."

class TalkPage(Page):
    title, icon = "Talk", "talk"

    def build(self):
        self.busy = False
        self.chat, self.orb, self.status = QTextBrowser(), Orb(), QLabel(HINT, wordWrap=True)
        self.entry = QLineEdit(placeholderText='Try "remind me to drink water at 3 pm"', maxLength=2000)
        self.entry.setAccessibleName("Type a message")
        self.box.addWidget(self.chat, 1)
        self.box.addWidget(self.orb, alignment=Qt.AlignmentFlag.AlignCenter)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.box.addWidget(self.status)
        self.box.addWidget(self.entry)
        self.box.addWidget(button("Stop speaking", self.stop))
        self.orb.clicked.connect(lambda: self.talk())
        self.entry.returnPressed.connect(lambda: self.talk(self.entry.text().strip()))

    def stop(self):
        import sounddevice
        sounddevice.stop()

    def say(self, who, text):
        safe = text.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br>")
        self.chat.append(f"<p><b>{who}</b><br>{safe}</p>")

    def set_state(self, state):
        self.orb.state, self.busy = state, state != "idle"
        self.status.setText({"idle": HINT}.get(state, state.title() + "..."))

    def talk(self, text=""):
        if self.busy:
            return
        self.entry.clear()
        self.set_state("thinking" if text else "listening")
        bridge, assistant, speech = self.app.bridge, self.app.assistant, self.app.speech
        def work():
            try:
                said = text or speech.listen()
                if not said:
                    return bridge.toast.emit("I didn't hear anything. Try again.")
                bridge.say.emit("You", said)
                bridge.state.emit("thinking")
                reply = assistant.ask(said)
                bridge.say.emit("Assistant", reply)
                bridge.state.emit("speaking")
                speech.say(reply)
            except Exception as error:
                bridge.toast.emit(f"That didn't work: {error}")
            finally:
                bridge.state.emit("idle")
        threading.Thread(target=work, daemon=True).start()
