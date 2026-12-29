@echo off
call .venv\Scripts\activate
pip install pyinstaller
pyinstaller --noconsole --name VoiceAssistant --paths src --collect-all edge_tts --collect-all sounddevice src\run_app.py
