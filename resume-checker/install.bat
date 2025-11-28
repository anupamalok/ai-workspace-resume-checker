@echo off
REM Resume Matcher - Installation Script for Windows

echo ==========================================
echo Resume Matcher - Installation Script
echo ==========================================
echo.

REM Check Python version
echo Checking Python version...
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

python --version
echo.

REM Create virtual environment
echo Creating virtual environment...
if exist "vllm-env" (
    echo Virtual environment already exists. Skipping...
) else (
    python -m venv vllm-env
    echo Virtual environment created
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call vllm-env\Scripts\activate.bat
echo Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo pip upgraded
echo.

REM Install dependencies
echo Installing dependencies...
echo This may take several minutes...
pip install -r requirements.txt
echo Dependencies installed
echo.

REM Check if resumes folder exists
if not exist "resumes" (
    echo Creating resumes folder...
    mkdir resumes
    echo Resumes folder created
    echo Note: Add your resume PDFs to the 'resumes' folder
    echo.
)

REM Check if FAISS index exists
if not exist "faiss_resume_index" (
    echo Warning: FAISS index not found. You'll need to build it after adding resumes.
    echo Run: python buildIndex.py
    echo.
) else (
    echo FAISS index found
    echo.
)

echo ==========================================
echo Installation Complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Add resume PDFs to the 'resumes' folder
echo 2. Build the index: python buildIndex.py
echo 3. Start the server: python server.py
echo 4. Install the Chrome extension from chrome-extension/
echo.
echo For detailed instructions, see INSTALL.md
echo.

pause

