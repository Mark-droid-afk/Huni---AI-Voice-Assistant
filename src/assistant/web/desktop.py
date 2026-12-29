"""Desktop mode: the same web interface in its own app window."""
import os, secrets, shutil, threading, webbrowser
import uvicorn
from dotenv import load_dotenv
from .api import create_app

def main():
    load_dotenv()
    code = os.getenv("HUNI_CODE") or secrets.token_urlsafe(16)
    os.environ["HUNI_CODE"] = code
    url = "http://localhost:8765/"
    edge = shutil.which("msedge") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    def show():
        if os.path.exists(edge):
            import subprocess
            subprocess.Popen([edge, f"--app={url}"])
        else:
            webbrowser.open(url)
    app = create_app()
    threading.Timer(1.5, show).start()
    uvicorn.run(app, host="127.0.0.1", port=8765)

if __name__ == "__main__":
    main()
