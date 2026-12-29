import math
from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtWidgets import *
from .theme import INK, UBE, MANGO, icon

def animate(target, prop, start, end, ms=260):
    a = QPropertyAnimation(target, prop, target)
    a.setStartValue(start)
    a.setEndValue(end)
    a.setDuration(ms)
    a.setEasingCurve(QEasingCurve.Type.OutCubic)
    a.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)

def fade(widget):
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    animate(effect, b"opacity", 0.0, 1.0)
    QTimer.singleShot(280, lambda: widget.setGraphicsEffect(None))

def button(text, action):
    b = QPushButton(text, objectName="go")
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.clicked.connect(lambda: action())
    return b

class Orb(QAbstractButton):
    """The talk button: a soft shape that moves while working."""
    def __init__(self):
        super().__init__()
        self.phase, self.state = 0.0, "idle"
        self.setFixedSize(170, 170)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Talk")
        timer = QTimer(self)
        timer.timeout.connect(self.tick)
        timer.start(30)

    def tick(self):
        self.phase += 0.03 if self.state == "idle" else 0.18
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        swing = 2 if self.state == "idle" else 7
        for radius, color, shift in ((74, "#D9CFEA", 0), (62, MANGO if self.state != "idle" else UBE, 2)):
            points = []
            for i in range(72):
                t = i / 72 * math.tau
                r = radius + swing * math.sin(3 * t + self.phase + shift)
                points.append(QPointF(85 + r * math.cos(t), 85 + r * math.sin(t)))
            p.setBrush(QColor(color))
            p.drawPolygon(QPolygonF(points))
        p.drawPixmap(61, 61, icon("talk", "white").pixmap(48, 48))

class Confirm(QWidget):
    def __init__(self, parent, text, done):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet("Confirm { background: rgba(39,26,58,150); }")
        self.setGeometry(parent.rect())
        card = QFrame(self, objectName="card")
        card.setFixedWidth(340)
        box = QVBoxLayout(card)
        label = QLabel(text, wordWrap=True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        box.addWidget(label)
        row = QHBoxLayout()
        for name, answer in (("Cancel", False), ("Yes, continue", True)):
            row.addWidget(button(name, lambda a=answer: (self.deleteLater(), done(a))))
        box.addLayout(row)
        QVBoxLayout(self).addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)
        self.done = done
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.show()
        self.setFocus()
        fade(self)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.deleteLater()
            self.done(False)

