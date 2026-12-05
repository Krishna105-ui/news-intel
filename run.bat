@echo off
setlocal
cd /d "%~dp0"
REM Use the Windows certificate store for pip, so installs work behind
REM antivirus/corporate proxies that re-sign HTTPS (avoids CERTIFICATE_VERIFY_FAILED).
set "PIP_USE_FEATURE=truststore"

REM ---- find a working Python (try the py launcher, then python) ----
set PYCMD=
py -3 --version >nul 2>&1 && set PYCMD=py -3
if not defined PYCMD python --version >nul 2>&1 && set PYCMD=python

if not defined PYCMD (
  echo.
  echo   ============================================================
  echo   Python was not found on this computer.
  echo   ============================================================
  echo.
  echo   1. Go to:  https://www.python.org/downloads/
  echo   2. Download Python 3 and run the installer.
  echo   3. IMPORTANT: on the FIRST screen, tick the box
  echo      "Add python.exe to PATH"  before clicking Install Now.
  echo   4. Close this window, then double-click run.bat again.
  echo.
  pause
  exit /b 1
)

echo Using Python: %PYCMD%
echo.

REM ---- create the environment on first run ----
if not exist .venv (
  echo Creating environment ^(first run only, please wait^)...
  %PYCMD% -m venv .venv
  if errorlevel 1 (
    echo Could not create the environment. See the message above.
    pause
    exit /b 1
  )
)

call .venv\Scripts\activate.bat

echo Installing components ^(first run may take a minute^)...
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
if errorlevel 1 (
  echo.
  echo Could not install components. Check your internet connection and try again.
  pause
  exit /b 1
)

echo.
echo Opening News Coverage Intelligence...
python desktop.py

echo.
echo ============================================================
echo The app has stopped. You can close this window now.
echo ============================================================
pause
endlocal
