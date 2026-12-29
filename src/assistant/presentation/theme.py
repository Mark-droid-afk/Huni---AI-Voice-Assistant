from PyQt6.QtCore import *
from PyQt6.QtGui import *
from PyQt6.QtSvg import QSvgRenderer

INK, UBE, MANGO, PAPER, LEAF = "#271A3A", "#4B2A73", "#FFB238", "#F6F4FA", "#2F7D6D"
ICONS = {"talk": '<path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3"/>',
         "tasks": '<path d="M9 6h11M9 12h11M9 18h11M3 6l1 1 2-2M3 12l1 1 2-2M3 18l1 1 2-2"/>',
         "money": '<path d="M3 7h16v13H3zM3 7l13-4v4M15 13h4"/>',
         "notes": '<path d="M6 3h9l4 4v14H6zM9 12h7M9 16h7"/>',
         "today": '<path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"/>',
         "settings": '<path d="M4 7h10M18 7h2M4 17h4M12 17h8M16 4v6M10 14v6"/>'}
STYLE = f"""
QWidget {{ background:{PAPER}; color:{INK}; font:14px 'Segoe UI'; }}
#side, #side QWidget {{ background:{INK}; }}
#side QPushButton {{ color:#D9CFEA; border:0; border-radius:10px; padding:11px 14px; text-align:left; }}
#side QPushButton:hover {{ background:#3A2955; }}
#side QPushButton:checked {{ background:{UBE}; color:white; }}
QLabel#title {{ font:600 26px 'Georgia'; }}
QLineEdit, QListWidget, QTextBrowser {{ background:white; border:1px solid #E2DCEC; border-radius:14px; padding:10px; }}
QLineEdit:focus {{ border:2px solid {UBE}; }}
QPushButton#go {{ background:{UBE}; color:white; border:0; border-radius:10px; padding:10px 18px; }}
QPushButton#go:hover, QPushButton#go:focus {{ background:{LEAF}; }}
#card {{ background:white; border-radius:18px; }} #card QLabel {{ background:white; }}
#toast {{ background:{INK}; color:white; border-radius:12px; padding:14px; }}
"""

def icon(name, color="#D9CFEA"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')
    pix = QPixmap(48, 48)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(pix)

def stylesheet(mode="light", size=14):
    style = STYLE.replace("14px", f"{size}px")
    if mode == "light":
        return style
    back, card, text = ("#000000", "#000000", "#FFFFFF") if mode == "contrast" else ("#1C1428", "#2C2140", "#F1ECFA")
    style = style.replace(PAPER, back).replace("background:white", f"background:{card}").replace(f"color:{INK}", f"color:{text}")
    return style + (" QLineEdit, QListWidget, QTextBrowser, QPushButton { border:2px solid white; }" if mode == "contrast" else "")
