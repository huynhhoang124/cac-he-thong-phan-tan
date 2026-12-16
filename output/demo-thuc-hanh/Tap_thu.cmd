@echo off
cd /d "%~dp0"
"..\..\.venv\Scripts\python.exe" -X utf8 tap_thu.py
if errorlevel 1 pause
