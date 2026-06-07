@echo off
cd /d "%~dp0"
where py >nul 2>&1 && py lab08.py client || python lab08.py client
pause
