@echo off

setlocal

cd /d "%~dp0"



echo ============================================================

echo   Lab 10 MPI - Tests then Demos

echo ============================================================

echo.



echo --- Automated tests ---

py lab10.py test

if errorlevel 1 (

    echo Tests failed.

    pause

    exit /b 1

)



echo.

echo --- Full demo output ---

py lab10.py demo

pause

