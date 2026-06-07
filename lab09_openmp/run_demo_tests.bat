@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Lab 09 OpenMP - Automated Demo Tests
echo ============================================================
echo.

py lab09.py test
set EXIT_CODE=%ERRORLEVEL%

echo.
if %EXIT_CODE%==0 (
    echo ============================================================
    echo   ALL TESTS PASSED
    echo ============================================================
) else (
    echo ============================================================
    echo   TESTS FAILED - exit code %EXIT_CODE%
    echo ============================================================
)

pause
exit /b %EXIT_CODE%
