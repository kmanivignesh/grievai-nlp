@echo off
REM ================================================================
REM  GrievAI Voice Agent - Quick Installation Script (Windows)
REM ================================================================

echo.
echo ====================================================================
echo   GRIEVAI VOICE AGENT INSTALLER
echo ====================================================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/6] Checking Python installation...
python --version
echo.

echo [2/6] Installing voice dependencies...
echo.

REM Install main packages
echo Installing SpeechRecognition, gtts, pydub, googletrans...
pip install SpeechRecognition>=3.10.0 gtts>=2.3.0 pydub>=0.25.0 googletrans==4.0.0rc1

if errorlevel 1 (
    echo [ERROR] Failed to install base packages
    pause
    exit /b 1
)

echo.
echo [3/6] Installing PyAudio (special handling for Windows)...
echo.

REM Try installing PyAudio directly first
pip install pyaudio >nul 2>&1

if errorlevel 1 (
    echo PyAudio direct install failed. Trying pipwin method...
    
    REM Install pipwin
    pip install pipwin
    
    if errorlevel 1 (
        echo [ERROR] Failed to install pipwin
        echo.
        echo MANUAL STEPS REQUIRED:
        echo 1. Download PyAudio wheel from:
        echo    https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
        echo 2. Install with: pip install PyAudio-X.X.XX-cpXXX-cpXXX-win_amd64.whl
        pause
        exit /b 1
    )
    
    REM Install PyAudio using pipwin
    pipwin install pyaudio
    
    if errorlevel 1 (
        echo [ERROR] pipwin install also failed
        echo.
        echo MANUAL STEPS REQUIRED:
        echo 1. Download PyAudio wheel from:
        echo    https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
        echo 2. Install with: pip install PyAudio-X.X.XX-cpXXX-cpXXX-win_amd64.whl
        pause
        exit /b 1
    )
) else (
    echo PyAudio installed successfully!
)

echo.
echo [4/6] Verifying installation...
echo.

REM Run dependency check
cd Application
python test_voice_dependencies.py

if errorlevel 1 (
    echo.
    echo [ERROR] Some dependencies are still missing
    echo Please check the error messages above
    pause
    exit /b 1
)

cd ..

echo.
echo [5/6] Installation completed successfully!
echo.

echo [6/6] Next steps:
echo.
echo 1. Start the Flask app:
echo    cd Application
echo    python app.py
echo.
echo 2. Open browser:
echo    http://localhost:5000/complaint
echo.
echo 3. Click "Voice Input" button and test recording
echo.
echo ====================================================================
echo   INSTALLATION COMPLETE!
echo ====================================================================
echo.

pause
