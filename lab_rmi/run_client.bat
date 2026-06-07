@echo off
cd /d "%~dp0"
where java >nul 2>&1
if errorlevel 1 (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-*") do set "PATH=%%D\bin;%PATH%"
)
if not exist bin (
    echo Run compile.bat first.
    exit /b 1
)
java -cp bin MultiplyClient %*
