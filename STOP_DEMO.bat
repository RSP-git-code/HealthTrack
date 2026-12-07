@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
 "$c = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if(-not $c){Write-Host 'No server is listening on port 8000.'; exit}; foreach($x in $c){ $p = Get-CimInstance Win32_Process -Filter ('ProcessId='+$x.OwningProcess); if($p.CommandLine -match 'manage.py runserver'){ Stop-Process -Id $x.OwningProcess -Force; Write-Host ('Stopped demo server, PID '+$x.OwningProcess) } else { Write-Host ('Port 8000 is used by PID '+$x.OwningProcess+', which is not this app. Not touching it.') } }"
echo You can also stop the server with Ctrl+C in its window.
pause
