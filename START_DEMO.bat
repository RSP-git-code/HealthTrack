@echo off
setlocal
cd /d "%~dp0"
title Patient Symptom Tracker - Demo Server
set PORT=8000
set PY=venv\Scripts\python.exe

if not exist "%PY%" (
  echo [ERROR] Virtual environment not found at venv\.
  echo Setup: python -m venv venv ^& venv\Scripts\pip install -r requirements.txt
  pause & exit /b 1
)
"%PY%" -c "import django" 2>nul || (
  echo [ERROR] Django is not installed in the venv.
  echo Run: venv\Scripts\pip install -r requirements.txt
  pause & exit /b 1
)

REM Already running? Just open the browser.
netstat -ano | findstr /R /C:":%PORT% .*LISTENING" >nul
if not errorlevel 1 (
  curl -s -o nul -f http://127.0.0.1:%PORT%/ 2>nul
  if not errorlevel 1 (
    echo Server already running at http://127.0.0.1:%PORT%/ - opening browser.
    start "" http://127.0.0.1:%PORT%/
    pause & exit /b 0
  )
  echo [ERROR] Port %PORT% is in use by another program that is not this app.
  echo Find it with: netstat -ano ^| findstr :%PORT%   then stop it, or run manually on another port:
  echo   venv\Scripts\python manage.py runserver 127.0.0.1:8001
  pause & exit /b 1
)

echo Applying migrations (existing data is kept)...
"%PY%" manage.py migrate --noinput || ( echo [ERROR] Migration failed. & pause & exit /b 1 )

echo Starting server (close this window or press Ctrl+C to stop)...
start "" /b powershell -NoProfile -Command "for($i=0;$i -lt 30;$i++){try{Invoke-WebRequest -UseBasicParsing http://127.0.0.1:%PORT%/ -TimeoutSec 2 | Out-Null; Write-Host 'Server is responding - opening browser.'; Start-Process 'http://127.0.0.1:%PORT%/'; exit}catch{Start-Sleep 1}}; Write-Host '[ERROR] Server did not respond within 30s.'"
"%PY%" manage.py runserver 127.0.0.1:%PORT% --noreload
echo.
echo Server stopped.
pause
