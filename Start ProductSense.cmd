@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".venv\Scripts\python.exe" goto check
py -3.11 -V >nul 2>&1 && goto py311
py -3.12 -V >nul 2>&1 && goto py312
python -c "import sys; sys.exit(sys.version_info[:2] not in ((3,11),(3,12)))" >nul 2>&1 || goto missing
python launch.py setup || goto failed
goto run
:py311
py -3.11 launch.py setup || goto failed
goto run
:py312
py -3.12 launch.py setup || goto failed
goto run
:check
".venv\Scripts\python.exe" launch.py check && goto run
".venv\Scripts\python.exe" launch.py setup || goto failed
:run
".venv\Scripts\python.exe" launch.py start --open-browser
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install Python 3.11 or 3.12 from python.org and select Add Python to PATH.
:failed
pause
exit /b 1
