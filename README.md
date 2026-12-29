# Huni (v7)
1. Double-click `setup.bat` (Windows, needs Python 3.10+). Next time use `run.bat`.
2. In Settings, paste your Groq API key, save, restart.

- Talk: tap the circle or press Ctrl+Alt+Space.
- Offline: install Ollama, run `ollama pull qwen3:4b`. Download the speech model once while online (set `OFFLINE=1` and talk once).
- Your apps and routines: edit `apps.json` and `routines.json`.
- Calendar: put your Google OAuth desktop `credentials.json` in this folder.
- Terminal mode: `python -m assistant.main --cli` (add `--wake` for "hey jarvis").
- Closing the window keeps it in the tray so reminders still ring.
- Windows .exe: run `build_exe.bat`, then keep `.env` in the folder you start it from.

## Web version
Add HUNI_CODE (8+ characters) to `.env`, then run `run_web.bat`. It shares data with the desktop app (`run.bat`).

## Deploy online
Use the Dockerfile on a host with HTTPS. Set GROQ_API_KEY and a long random HUNI_CODE there, and mount a persistent disk or the data is lost on redeploy.

## Offline AI
Install Ollama and run `ollama pull qwen3:4b`. Typed chat then works without internet or a Groq key.

## Smart devices
Copy devices.example.json to devices.json and paste your plug or light on/off web links. Only the owner account can use them.
