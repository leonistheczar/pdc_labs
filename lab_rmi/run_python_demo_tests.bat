@echo off

setlocal

cd /d "%~dp0"



echo ============================================================

echo   Python RMI Client Demo Tests

echo   (Start run_python_server.bat in another terminal first)

echo ============================================================

echo.



py lab_rmi.py test-client

exit /b %ERRORLEVEL%

