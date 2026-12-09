@echo off
setlocal enabledelayedexpansion
title MarketDSA - Live Stock Market ^& Trading Platform (MySQL)
cd /d "%~dp0"

echo ======================================================================
echo       Starting MarketDSA Platform (MySQL + Role-Based Login)
echo ======================================================================
echo.

:: Detect Python executable
set "PYTHON_EXE="

if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" (
    set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
) else (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
        if exist "%%D\python.exe" set "PYTHON_EXE=%%D\python.exe"
    )
)

if not defined PYTHON_EXE (
    where py.exe >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=py"
)

if not defined PYTHON_EXE (
    where python.exe >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=python"
)

if not defined PYTHON_EXE (
    echo [ERROR] Python was not found on your system!
    echo Please install Python 3.8+ or add it to PATH.
    echo.
    pause
    exit /b 1
)

echo [OK] Using Python: %PYTHON_EXE%
"%PYTHON_EXE%" -c "import pymysql" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing MySQL driver ^(pymysql + cryptography^)...
    "%PYTHON_EXE%" -m pip install pymysql cryptography
)

:: Stop any previous MarketDSA Python server still holding port 5000
for /f "tokens=5" %%P in ('netstat -aon ^| findstr ":5000 " ^| findstr "LISTENING"') do call :kill_if_python %%P

echo [OK] Starting local server ^(browser will open at the Login screen^)...
echo.

set PYTHONUNBUFFERED=1
"%PYTHON_EXE%" server.py

echo.
echo [NOTICE] Server stopped.
pause
exit /b 0

:kill_if_python
tasklist /FI "PID eq %~1" /NH 2>nul | findstr /I "python" >nul 2>&1
if not errorlevel 1 (
    echo [INFO] Stopping previous Python server on port 5000 - PID %~1
    taskkill /F /PID %~1 >nul 2>&1
)
exit /b 0

