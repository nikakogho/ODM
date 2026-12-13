@echo off
cd /d "%~dp0"
python desk\server.py --open
if errorlevel 1 pause
