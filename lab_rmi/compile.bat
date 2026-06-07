@echo off
cd /d "%~dp0"
where java >nul 2>&1
if errorlevel 1 (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-*") do set "PATH=%%D\bin;%PATH%"
)
if not exist bin mkdir bin
javac -d bin MultiplyIntf.java MultiplyServer.java MultiplyClient.java
if %ERRORLEVEL% EQU 0 (
    echo Compiled successfully. Output in bin\
) else (
    echo Compilation failed.
    exit /b 1
)
