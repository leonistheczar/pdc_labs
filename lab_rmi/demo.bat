@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

REM Use Temurin JDK if java is not on PATH yet
where java >nul 2>&1
if errorlevel 1 (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-*") do (
        set "PATH=%%D\bin;%PATH%"
        goto :jdk_found
    )
    echo ERROR: java not found. Install Temurin JDK or open a new terminal after install.
    exit /b 1
)
:jdk_found

echo ============================================================
echo   Java RMI - Multiplication Demo
echo ============================================================
echo.

call compile.bat
if errorlevel 1 exit /b 1

echo.
echo ------------------------------------------------------------
echo   HOW TO RUN THIS DEMO (2 terminals)
echo ------------------------------------------------------------
echo.
echo   TERMINAL 1  (Server - keep running):
echo     cd "%~dp0"
echo     run_server.bat
echo.
echo   You should see:
echo     RMI server started
echo     Java RMI registry created.
echo     MultiplyServer bound in registry
echo     Waiting for remote multiply requests...
echo.
echo   TERMINAL 2  (Tests - this window):
echo     cd "%~dp0"
echo     run_demo_tests.bat
echo.
echo ------------------------------------------------------------
echo.
set /p READY="Start server in another terminal, then press ENTER here to run tests... "

call run_demo_tests.bat
echo.
echo Demo finished. Press Ctrl+C in the server terminal to stop it.
pause
