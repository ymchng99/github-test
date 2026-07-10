@echo off
setlocal
cd /d "%~dp0"

set "PYEXE="
for /f "delims=" %%P in ('where python 2^>nul') do (
    if not defined PYEXE (
        "%%P" -c "import sys" >nul 2>nul
        if not errorlevel 1 set "PYEXE=%%P"
    )
)
if not defined PYEXE (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    )
)
if not defined PYEXE (
    echo Python installation not found. Please install Python from python.org.
    pause
    exit /b 1
)

echo Using Python: %PYEXE%

if not exist venv (
    "%PYEXE%" -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt --quiet
python app.py

pause
