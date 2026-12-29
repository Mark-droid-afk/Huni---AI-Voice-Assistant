@echo off
cd /d %~dp0
if not exist .venv\Scripts\activate (echo Run setup.bat first. & pause & exit /b)
call .venv\Scripts\activate
start http://localhost:8000
uvicorn assistant.web.api:create_app --factory
pause
