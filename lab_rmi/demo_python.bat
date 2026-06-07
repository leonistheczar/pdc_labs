@echo off

setlocal

cd /d "%~dp0"



echo ============================================================

echo   Python RMI - Multiplication Demo

echo ============================================================

echo.

echo   OPTION A - One window (registry + server + tests):

echo     py lab_rmi.py demo

echo.

echo   OPTION B - Two terminals (like Java demo.bat):

echo     TERMINAL 1:  run_python_server.bat

echo     TERMINAL 2:  run_python_demo_tests.bat

echo.

echo ------------------------------------------------------------

echo.

set /p MODE="Run one-shot demo now? [Y/n]: "

if /i "%MODE%"=="n" goto :two_term



py lab_rmi.py demo

pause

exit /b %ERRORLEVEL%



:two_term

echo.

echo Start run_python_server.bat in another terminal, then press ENTER...

pause >nul

call run_python_demo_tests.bat

pause

