@echo off
rem ASCII only on purpose: cmd.exe mangles multi-byte UTF-8 lines in batch files.
setlocal
set "H=%USERPROFILE%\nawa-pc"
if not exist "%H%" mkdir "%H%"
cd /d "%H%"
set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if defined PY goto havepy
echo Installing Python, please wait...
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
set "PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
:havepy
if exist "%H%\token.txt" goto havetoken
echo.
set /p TOK=Paste your Hugging Face token, then press Enter: 
>"%H%\token.txt" echo %TOK%
:havetoken
powershell -NoProfile -Command "Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/kaledgmal71-commits/dhad/main/tools/pc/worker.py -OutFile '%H%\worker.py'"
schtasks /query /tn NawaPC >nul 2>nul
if errorlevel 1 schtasks /create /tn NawaPC /sc onlogon /rl limited /tr "\"%~f0\"" >nul
:loop
%PY% "%H%\worker.py"
echo Worker stopped. Restarting in 60 seconds...
timeout /t 60 /nobreak >nul
goto loop
