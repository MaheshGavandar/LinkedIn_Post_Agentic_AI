@echo off
REM Daily runner for Windows Task Scheduler.
REM Point Task Scheduler at this file to run the crew once per day.
cd /d "%~dp0"
set PYTHONUTF8=1
call .venv\Scripts\activate.bat
python main.py >> run.log 2>&1
