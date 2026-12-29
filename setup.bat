@echo off
cd /d %~dp0
if not exist .venv py -3.12 -m venv .venv || python -m venv .venv
call .venv\Scripts\activate
pip install -e .[wake,offline,calendar]
if not exist .env copy .env.example .env
python -m assistant.main
