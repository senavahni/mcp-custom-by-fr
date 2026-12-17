@echo off
rem Hentikan server & worker dengan rapi (file stop, lihat scripts\stopctl.py). Yang tidak berhenti
rem dalam batas waktu dimatikan paksa; job yang terputus dipulihkan reaper worker berikutnya.
call "%~dp0env.bat"
"%PY%" scripts\stopctl.py %*
if not errorlevel 1 goto done
echo Mematikan paksa proses yang tersisa...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -match 'run_(worker|server)\.py' -and $_.CommandLine -match 'envs.mcp' } | ForEach-Object { taskkill /PID $_.ProcessId /T /F | Out-Null }" >nul 2>&1
"%PY%" scripts\stopctl.py --timeout 0 >nul
:done
echo stop-all selesai
