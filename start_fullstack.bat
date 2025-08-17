@echo off
echo 🚀 Starting Full-Stack RAG Product Analysis System
echo ================================================
echo.

echo 🎯 This will start both Backend (FastAPI) and Frontend (Next.js) servers
echo.
echo Backend will run on: http://127.0.0.1:8000
echo Frontend will run on: http://localhost:3000
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause >nul

echo.
echo 🔄 Starting Backend Server...
start "Backend Server" cmd /k "cd /d \"D:\MCP\final TTS GPT\Backend\" && call start_backend.bat"

echo ⏳ Waiting 3 seconds for backend to initialize...
timeout /t 3 /nobreak >nul

echo 🔄 Starting Frontend Server...
start "Frontend Server" cmd /k "cd /d \"D:\MCP\final TTS GPT\TTS-Sirbuland-GPT\" && call start_frontend.bat"

echo.
echo ✅ Both servers are starting up!
echo.
echo 📖 Backend API Documentation: http://127.0.0.1:8000/docs
echo 🌐 Frontend Application: http://localhost:3000
echo.
echo 💡 Tips:
echo - Both servers have auto-reload enabled
echo - Check the separate terminal windows for logs
echo - Use Ctrl+C in each terminal to stop servers
echo.

REM Wait a bit more then try to open the browser
echo ⏳ Opening application in browser...
timeout /t 5 /nobreak >nul

REM Try to open the frontend in the default browser
start http://localhost:3000

echo.
echo 🎉 Full-stack application is now running!
echo.
echo If the browser didn't open automatically:
echo - Frontend: http://localhost:3000
echo - Backend API: http://127.0.0.1:8000/docs
echo.
pause
