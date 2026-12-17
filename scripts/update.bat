@echo off
rem Perbarui instalasi: stop rapi -> git pull -> pip install (lock) -> migrate -> db-check -> start.
rem Berhenti di langkah pertama yang gagal; server/worker tidak dijalankan ulang bila ada yang gagal.
call "%~dp0env.bat"
rem git portabel bila git belum ada di PATH
where git >nul 2>&1 || set "PATH=D:\Data.Fahrul\Documents\PortableDev\Git\cmd;%PATH%"

call "%~dp0stop-all.bat"

git pull --ff-only
if errorlevel 1 (echo GAGAL: git pull & exit /b 1)

"%PY%" -m pip install -r requirements.lock.txt
if errorlevel 1 (echo GAGAL: pip install & exit /b 1)

"%PY%" scripts\manage.py migrate
if errorlevel 1 (echo GAGAL: migrate & exit /b 1)

"%PY%" scripts\manage.py db-check
if errorlevel 1 (echo GAGAL: db-check & exit /b 1)

call "%~dp0start-all.bat"
echo update selesai; cek kesiapan: "%PY%" scripts\healthcheck.py
