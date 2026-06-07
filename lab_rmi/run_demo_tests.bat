@echo off
setlocal
cd /d "%~dp0"

where java >nul 2>&1
if errorlevel 1 (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-*") do (
        set "PATH=%%D\bin;%PATH%"
        goto :jdk_found
    )
    echo ERROR: java not found.
    exit /b 1
)
:jdk_found

if not exist bin (
    echo Run compile.bat first.
    exit /b 1
)

echo ============================================================
echo   RMI Client Demo Tests
echo ============================================================
echo.

call :test "Test 1 - integers" 7 8 56
call :test "Test 2 - decimals" 12.5 4 50
call :test "Test 3 - negative" -6 9 -54
call :test "Test 4 - zero" 99 0 0

echo ============================================================
echo   All demo tests completed.
echo ============================================================
exit /b 0

:test
echo --- %~1 ---
echo Command: java -cp bin MultiplyClient %~2 %~3
echo Expected: %~2 x %~3 = %~4
java -cp bin MultiplyClient %~2 %~3
echo.
goto :eof
