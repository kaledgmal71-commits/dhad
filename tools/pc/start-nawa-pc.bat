@echo off
chcp 65001 >nul
setlocal
set "H=%USERPROFILE%\nawa-pc"
if not exist "%H%" mkdir "%H%"
cd /d "%H%"
where py >nul 2>nul
if errorlevel 1 (
  echo تثبيت Python ...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
)
if not exist "%H%\token.txt" (
  set /p TOK=ألصق توكن Hugging Face ثم Enter: 
  >"%H%\token.txt" echo %TOK%
)
powershell -NoProfile -Command "Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/kaledgmal71-commits/dhad/main/tools/pc/worker.py -OutFile '%H%\worker.py'"
schtasks /query /tn NawaPC >nul 2>nul
if errorlevel 1 schtasks /create /tn NawaPC /sc onlogon /rl limited /tr "\"%~f0\"" >nul
:loop
py -3 "%H%\worker.py"
echo توقف العامل، إعادة بعد دقيقة ...
timeout /t 60 /nobreak >nul
goto loop
