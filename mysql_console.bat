@echo off
title MarketDSA - MySQL Command Line (marketdsa_db)
cd /d "%~dp0"

set "MYSQL_EXE="
where mysql.exe >nul 2>&1
if not errorlevel 1 set "MYSQL_EXE=mysql"

if not defined MYSQL_EXE (
    if exist "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" (
        set "MYSQL_EXE=C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    )
)

if not defined MYSQL_EXE (
    echo [ERROR] mysql.exe was not found. Please add MySQL bin folder to PATH.
    pause
    exit /b 1
)

echo Connecting to MySQL database: marketdsa_db
echo Tip: Run SHOW TABLES; or SELECT id, username, role, balance, status FROM users;
echo.
"%MYSQL_EXE%" -u root -p marketdsa_db
pause
