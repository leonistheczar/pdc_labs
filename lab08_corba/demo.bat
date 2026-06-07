@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1 && set PY=py || set PY=python
where %PY% >nul 2>&1 || (
    echo ERROR: Python not found. Install from https://www.python.org/downloads/
    exit /b 1
)

echo ============================================================
echo   Lab 08 - CORBA Demo (Python)
echo ============================================================
echo.
echo   Modes:
echo     demo.bat          - all-in-one (naming + server + client)
echo     run_naming.bat    - terminal 1
echo     run_server.bat    - terminal 2 (after naming)
echo     run_client.bat    - terminal 3 (after server)
echo.
%PY% lab08.py demo
pause
