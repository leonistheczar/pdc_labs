@echo off
cd /d "%~dp0"
where py >nul 2>&1 && py lab08.py naming || python lab08.py naming
pause
