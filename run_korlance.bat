@echo off
title KORLANCE Online Assessment Platform Server
echo ==============================================================================
echo KORLANCE PRIVATE LIMITED - ONLINE EXAMINATION & PROCTORING PLATFORM
echo Tagline: BUILD TODAY, LEAD TOMORROW.
echo ==============================================================================

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment 'venv' was not found in current folder.
    echo Please make sure you are in the project folder containing 'venv'.
    pause
    exit /b 1
)

echo Activating virtual environment (venv)...
call venv\Scripts\activate.bat

echo Running Django system check...
python manage.py check

echo Applying any pending database migrations...
python manage.py migrate --noinput

echo.
echo ==============================================================================
echo KORLANCE SERVER RUNNING IN VENV:
echo Candidate Registration Portal : http://127.0.0.1:8000/
echo Admin Executive Portal        : http://127.0.0.1:8000/admin/
echo ==============================================================================
echo Press Ctrl+C in this terminal window to stop the server at any time.
echo.

python manage.py runserver 127.0.0.1:8000
pause
