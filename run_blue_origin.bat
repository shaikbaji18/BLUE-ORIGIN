@echo off
title BLUE ORIGIN Recruitment & Internship Platform Server
echo ==============================================================================
echo BLUE ORIGIN PRIVATE LIMITED - RECRUITMENT & INTERNSHIP PLATFORM
echo Tagline: BUILD TODAY. LEAD TOMORROW.
echo ==============================================================================

if not exist "venv\Scripts\python.exe" (
    echo Creating isolated Python virtual environment ^(venv^)...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment 'venv'.
        pause
        exit /b 1
    )
    echo Installing requirements inside venv...
    call venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    echo Activating virtual environment ^(venv^)...
    call venv\Scripts\activate.bat
)

if not exist ".env" (
    echo [INFO] Using local dev environment variables ^(DJANGO_DEBUG=True^)...
    set DJANGO_DEBUG=True
    set DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
)

echo Running Django system check...
python manage.py check

if not exist "db.sqlite3" (
    echo Initializing and seeding local SQLite database...
    python manage.py migrate --noinput
    python seed_full_database.py
) else (
    echo Applying any pending database migrations...
    python manage.py migrate --noinput
)

echo Collecting static assets...
python manage.py collectstatic --noinput

echo.
echo ==============================================================================
echo BLUE ORIGIN SERVER RUNNING IN ISOLATED VENV:
echo Public 3D Homepage Portal : http://127.0.0.1:8000/
echo Candidate Enrollment      : http://127.0.0.1:8000/enroll/
echo Admin Executive Portal    : http://127.0.0.1:8000/thuu/
echo ==============================================================================
echo Press Ctrl+C in this terminal window to stop the server at any time.
echo.

python manage.py runserver 127.0.0.1:8000
pause
