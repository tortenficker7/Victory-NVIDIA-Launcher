@echo off
cd /d "%~dp0"
call :launch
if not errorlevel 1 exit /b 0

echo Python is missing. Installing it now...
where winget >nul 2>&1
if errorlevel 1 goto manual
winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto manual

set "PATH=%LocalAppData%\Programs\Python\Python312;%LocalAppData%\Programs\Python\Python312\Scripts;%PATH%"
call :launch
if not errorlevel 1 exit /b 0

echo Python is installed. Close this window and double-click Start.bat again.
pause
exit /b 0

:manual
echo Install Python 3 from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
start https://www.python.org/downloads/
pause
exit /b 1

:launch
set "PY="
where py >nul 2>&1 && py -3 -c "import tkinter" >nul 2>&1 && set "PY=py -3"
if not defined PY (
  where python >nul 2>&1 && python -c "import tkinter" >nul 2>&1 && set "PY=python"
)
if not defined PY if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  set "PY=%LocalAppData%\Programs\Python\Python312\python.exe"
)
if not defined PY exit /b 1
echo Setting up what Play needs. It will ask for the game folder, then install victory.exe there.
%PY% -c "from backend import prepare_machine; prepare_machine()"
if errorlevel 1 echo Setup could not finish. The window will still open.
%PY% launcher.py
exit /b 0
