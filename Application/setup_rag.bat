@echo off
echo ========================================
echo   GrievAI RAG Setup Script
echo ========================================
echo.

echo [1/3] Checking dependencies...
python -c "import sentence_transformers" 2>nul
if errorlevel 1 (
    echo ERROR: sentence-transformers not installed
    echo.
    echo Please run: pip install sentence-transformers
    echo.
    pause
    exit /b 1
)
echo OK - sentence-transformers found

echo.
echo [2/3] Building vector index...
echo This will take 30-60 seconds...
echo.
python rag\build_index.py
if errorlevel 1 (
    echo ERROR: Index building failed
    echo.
    pause
    exit /b 1
)

echo.
echo [3/3] Testing retrieval...
python rag\test_retrieval.py
if errorlevel 1 (
    echo WARNING: Some tests failed, but RAG may still work
)

echo.
echo ========================================
echo   RAG SETUP COMPLETE!
echo ========================================
echo.
echo You can now:
echo   1. Run: python app.py
echo   2. Open: http://localhost:5000/complaint
echo   3. Submit a test complaint
echo   4. See AI response preview appear!
echo.
echo Troubleshooting:
echo   - If RAG still fails, check Application\.env has API keys
echo   - GEMINI_API_KEY should be set for best results
echo   - Template fallback will always work (no API key needed)
echo.
pause
