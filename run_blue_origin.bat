@echo off
title BLUE ORIGIN EdTech & Internship Platform Server
echo ==============================================================================
echo BLUE ORIGIN PRIVATE LIMITED - EDTECH, INTERNSHIP & ASSESSMENT PLATFORM
echo Tagline: BUILD TODAY. LEAD TOMORROW.
echo ==============================================================================

if not exist "venv\Scripts\python.exe" (
    echo Creating isolated Python virtual environment ^(venv^)...
    python -m venv venv
    call venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    echo Activating virtual environment ^(venv^)...
    call venv\Scripts\activate.bat
)

echo Running Django system check...
python manage.py check

echo Applying any pending database migrations...
python manage.py migrate --noinput

echo Collecting static assets...
python manage.py collectstatic --noinput

echo.
echo ==============================================================================
echo BLUE ORIGIN SERVER RUNNING IN ISOLATED VENV:
echo Public Homepage & Video Hero : http://127.0.0.1:8000/homepage/
echo All Domains                  : http://127.0.0.1:8000/domains/
echo Course Enrollment            : http://127.0.0.1:8000/enroll/
echo Admin Executive Portal       : http://127.0.0.1:8000/thuu/
echo ==============================================================================
echo Press Ctrl+C in this terminal window to stop the server at any time.
echo.

python manage.py runserver 127.0.0.1:8000
pause
