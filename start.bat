@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv
.venv\Scripts\python.exe -X utf8 -m pip install -r requirements.txt
if errorlevel 1 goto end
start http://127.0.0.1:8015
.venv\Scripts\python.exe -X utf8 -m uvicorn app.main:app --host 127.0.0.1 --port 8015
:end
pause
