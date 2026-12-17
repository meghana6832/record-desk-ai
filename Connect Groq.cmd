@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" groq_setup.py
if errorlevel 1 pause
