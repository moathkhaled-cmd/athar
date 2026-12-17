@echo off
cd /d "%~dp0"
set "PYTHON=python"
where py >nul 2>nul && set "PYTHON=py -3"
if not exist .venv\Scripts\python.exe %PYTHON% -m venv .venv
if not exist .venv\Scripts\python.exe goto failed
set "PYTHON=.venv\Scripts\python.exe"
%PYTHON% -c "import flask" 2>nul || %PYTHON% -m pip install -r requirements.txt
:run
echo Visit http://127.0.0.1:5050 when the server starts.
%PYTHON% app.py
if not errorlevel 1 exit /b
:failed
echo Check that Python 3.12 or later is installed and try again.
pause
