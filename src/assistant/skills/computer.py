import io, subprocess, sys, webbrowser
from pathlib import Path
from urllib.parse import quote
from ..domain.models import Skill

APPS = {"win32": {"notepad": "notepad", "calculator": "calc"},
        "darwin": {"notepad": ["open", "-a", "TextEdit"], "calculator": ["open", "-a", "Calculator"]},
        "linux": {"notepad": "gedit", "calculator": "gnome-calculator"}}
KEYS = {"play": "playpause", "pause": "playpause", "next": "nexttrack", "previous": "prevtrack",
        "louder": "volumeup", "quieter": "volumedown", "mute": "volumemute"}
FOLDERS = ("Desktop", "Documents", "Downloads")

def open_app(name):
    command = APPS.get(sys.platform, {}).get(name.lower())
    if not command:
        return "That app is not on the allowed list."
    subprocess.Popen(command)
    return "Opened."

def open_website(url):
    webbrowser.open(url if url.startswith("http") else f"https://{url}")
    return "Opened."

def media(action):
    import pyautogui
    pyautogui.press(KEYS[action.lower()])
    return "Done."

def find_files(name):
    hits = (str(p) for folder in FOLDERS for p in (Path.home() / folder).rglob("*")
            if name.lower() in p.name.lower())
    return "\n".join(h for _, h in zip(range(10), hits)) or "No matches."

def read_pdf(path):
    from pypdf import PdfReader
    return "\n".join(page.extract_text() or "" for page in PdfReader(Path(path).expanduser()).pages)

def clipboard():
    import pyperclip
    return pyperclip.paste() or "Clipboard is empty."

def system_info():
    import psutil, requests
    try:
        requests.head("https://www.google.com", timeout=3)
        online = "online"
    except requests.RequestException:
        online = "offline"
    battery = psutil.sensors_battery()
    free = psutil.disk_usage(str(Path.home())).free / 1e9
    return f"Battery: {battery.percent if battery else 'n/a'}; free disk: {free:.0f} GB; {online}"

def dictate(text):
    with open("dictation.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n")
    return "Saved to dictation.txt"

def email_draft(to, subject, body):
    webbrowser.open(f"mailto:{quote(to)}?subject={quote(subject)}&body={quote(body)}")
    return "Draft opened. Review it before sending."

def build(llm):
    def explain_screen(question):
        from PIL import ImageGrab
        shot = ImageGrab.grab().convert("RGB")
        shot.thumbnail((1600, 1600))
        buffer = io.BytesIO()
        shot.save(buffer, "PNG")
        return llm.see(question, buffer.getvalue())

    def study_mode():
        open_app("notepad")
        return open_website("classroom.google.com")

    return [Skill("open_app", "Open notepad or calculator", open_app, {"name": "app name"}),
            Skill("open_website", "Open a website", open_website, {"url": "address"}),
            Skill("media_control", "Media and volume", media, {"action": ", ".join(KEYS)}),
            Skill("find_files", "Find files by name", find_files, {"name": "part of file name"}),
            Skill("read_pdf", "Read a PDF to summarize or quiz from it", read_pdf, {"path": "full file path"}),
            Skill("read_clipboard", "Read copied text to summarize, rewrite or translate", clipboard),
            Skill("system_info", "Battery, storage, internet", system_info),
            Skill("dictate", "Save dictated words exactly", dictate, {"text": "words"}),
            Skill("email_draft", "Open an email draft (never sends)", email_draft,
                  {"to": "address or empty", "subject": "subject", "body": "message"}),
            Skill("explain_screen", "Screenshot and explain what's on screen", explain_screen, {"question": "what to explain"}),
            Skill("study_mode", "Routine: open notes and Google Classroom", study_mode)]
