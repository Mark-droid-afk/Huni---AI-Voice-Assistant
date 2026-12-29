import hashlib, os
from PyQt6.QtWidgets import QInputDialog, QLineEdit

def make_pin(pin):
    if not (pin.isascii() and pin.isdigit() and 4 <= len(pin) <= 8):
        raise ValueError("PIN must be 4 to 8 digits.")
    salt = os.urandom(16)
    return f"{salt.hex()}${hashlib.pbkdf2_hmac('sha256', pin.encode(), salt, 200_000).hex()}"

def matches(pin, stored):
    salt, expected = stored.split("$")
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 200_000).hex() == expected

def unlock():
    stored = os.getenv("PIN_HASH")
    for _ in range(3 if stored else 0):
        pin, ok = QInputDialog.getText(None, "Locked", "Enter your PIN", QLineEdit.EchoMode.Password)
        if not ok:
            break
        if matches(pin, stored):
            return True
    return not stored
