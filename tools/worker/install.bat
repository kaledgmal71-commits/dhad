@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo === تثبيت عامل نواة ===
where py >nul 2>nul || (echo تثبيت Python... & winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements)
where node >nul 2>nul || (echo تثبيت Node... & winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements)
echo.
echo إن ظهر خطأ "py غير معروف" فأغلق هذه النافذة وأعد تشغيل الملف مرة أخرى بعد انتهاء التثبيت.
py -3 -m venv venv || goto :err
call venv\Scripts\activate.bat
python -m pip install -q --upgrade pip
python -m pip install -q huggingface_hub tokenizers datasets || goto :err
if not exist config.json (
  set /p TOK=الصق رمز Hugging Face ^(صلاحية write^) ثم Enter: 
  > config.json echo {"hf_token": "%TOK%"}
)
schtasks /create /tn "NawaWorker" /sc onlogon /rl limited /f /tr "\"%~dp0venv\Scripts\pythonw.exe\" \"%~dp0worker.py\"" >nul
echo تم. يعمل العامل الآن في الخلفية ويبدأ تلقائيًا مع كل تسجيل دخول.
start "" "%~dp0venv\Scripts\pythonw.exe" "%~dp0worker.py"
pause
exit /b 0
:err
echo حدث خطأ في التثبيت؛ صوّر هذه النافذة وأرسلها.
pause
exit /b 1
