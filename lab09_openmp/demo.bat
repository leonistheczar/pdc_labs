@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Lab 09 OpenMP - Tests then Demos
echo ============================================================
echo.

echo --- Automated tests ---
py lab09.py test
if errorlevel 1 (
    echo Tests failed. Fix before running demos.
    pause
    exit /b 1
)

echo.
echo --- Full demo output ---
py lab09.py demo
pause
