@echo off
echo 🚀 Starting RAG Product Analysis Backend Server...
echo.

REM Navigate to backend directory
cd /d "D:\MCP\final TTS GPT\Backend"

REM Activate virtual environment
echo 🔄 Activating virtual environment...
call .venv\Scripts\activate.bat

REM Check if activation was successful
if "%VIRTUAL_ENV%"=="" (
    echo ❌ Virtual environment activation failed!
    echo Please ensure .venv exists and is properly configured.
    pause
    exit /b 1
)

echo ✅ Virtual environment activated: %VIRTUAL_ENV%
echo.

REM Start the FastAPI server
echo 🎯 Starting FastAPI server on http://127.0.0.1:8000
echo 📖 API Documentation available at: http://127.0.0.1:8000/docs
echo 🔄 Server will auto-reload on code changes
echo.
echo Press Ctrl+C to stop the server
echo.

uvicorn app:app --host 127.0.0.1 --port 8000 --reload

REM If uvicorn command fails, show error message
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ❌ Failed to start FastAPI server!
    echo.
    echo Common issues:
    echo 1. Missing dependencies - run: pip install -r requirements.txt
    echo 2. Port already in use - try different port: uvicorn app:app --port 8001 --reload
    echo 3. Missing environment variables - check .env file
    echo.
    pause
)
