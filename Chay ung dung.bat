@echo off
setlocal
pushd "%~dp0" || goto :failed

if exist ".venv\Scripts\python.exe" goto :with_venv

py -3 --version >nul 2>&1
if not errorlevel 1 goto :with_py
python --version >nul 2>&1
if not errorlevel 1 goto :with_python

echo Python 3 was not found. Install Python first and see Readme.md.
goto :failed_in_project

:with_venv
".venv\Scripts\python.exe" "start.py"
goto :result

:with_py
py -3 "start.py"
goto :result

:with_python
python "start.py"

:result
if errorlevel 1 goto :failed_in_project
popd
exit /b 0

:failed_in_project
popd
:failed
echo The app could not start. Check the message above, or see Readme.md.
pause
exit /b 1
