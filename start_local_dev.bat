@echo off
REM 🚀 TikTok Analytics Pro - Local Development Startup Script (Windows)
REM This script starts both backend and frontend in the correct order

echo 🚀 Starting TikTok Analytics Pro Local Development Environment
echo ============================================================

echo Step 1: Checking prerequisites...

REM Check Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js not found. Please install Node.js 18+ from nodejs.org
    pause
    exit /b 1
) else (
    for /f "tokens=*" %%i in ('node --version') do set NODE_VERSION=%%i
    echo ✅ Node.js found: %NODE_VERSION%
)

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found. Please install Python 3.9+ from python.org
    pause
    exit /b 1
) else (
    for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
    echo ✅ Python found: %PYTHON_VERSION%
)

echo.
echo Step 2: Checking project structure...

REM Check if we're in the right directory
if not exist "Backend" (
    echo ❌ Backend directory not found
    echo Please run this script from the project root directory
    pause
    exit /b 1
)

if not exist "frontend" (
    echo ❌ frontend directory not found
    echo Please run this script from the project root directory
    pause
    exit /b 1
)

echo ✅ Project structure looks good

echo.
echo Step 3: Checking environment files...

REM Check backend .env
if exist "Backend\.env" (
    echo ✅ Backend .env file found
) else (
    echo ⚠️  Backend .env file not found
    if exist "Backend\.env.example" (
        echo Creating from template...
        copy "Backend\.env.example" "Backend\.env"
        echo 📝 Please edit Backend\.env with your API keys
    ) else (
        echo ❌ Backend\.env.example not found
    )
)

REM Check frontend .env.local
if exist "frontend\.env.local" (
    echo ✅ Frontend .env.local file found
) else (
    echo ⚠️  Frontend .env.local file not found
    echo Creating basic configuration...
    (
        echo NEXT_PUBLIC_API_URL=http://localhost:8000
        echo NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_api_key
        echo NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
        echo NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_firebase_project_id
        echo NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
        echo NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
        echo NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
    ) > "frontend\.env.local"
    echo 📝 Please edit frontend\.env.local with your Firebase config
)

echo.
echo Step 4: Installing dependencies...

REM Install backend dependencies
echo Installing backend dependencies...
cd Backend

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
)

REM Activate virtual environment and install requirements
echo Activating virtual environment...
call venv\Scripts\activate.bat

if exist "requirements.txt" (
    echo Installing Python packages...
    pip install -r requirements.txt
) else (
    echo ❌ requirements.txt not found in Backend directory
    pause
    exit /b 1
)

cd ..

REM Install frontend dependencies
echo Installing frontend dependencies...
cd frontend

if exist "package.json" (
    echo Installing Node.js packages...
    npm install
) else (
    echo ❌ package.json not found in frontend directory
    pause
    exit /b 1
)

cd ..

echo.
echo ✅ Dependencies installed successfully

echo.
echo Step 5: Starting services...

echo 🚀 Starting Backend and Frontend...

REM Start backend in new window
echo Starting Backend (FastAPI)...
start "TikTok Analytics Pro - Backend" cmd /k "cd Backend && venv\Scripts\activate.bat && uvicorn app:app --reload --host 0.0.0.0 --port 8000"

REM Wait a moment for backend to start
timeout /t 5 /nobreak >nul

REM Start frontend in new window
echo Starting Frontend (Next.js)...
start "TikTok Analytics Pro - Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo 🚀 Services starting in separate windows...

echo.
echo 📱 Access URLs:
echo 🎨 Frontend: http://localhost:3000
echo ⚙️  Backend API: http://localhost:8000
echo 📚 API Docs: http://localhost:8000/docs

echo.
echo 💡 Tips:
echo • Two new command windows opened for Backend and Frontend
echo • Close those windows to stop the services
echo • Check Backend\.env for API key configuration
echo • Check frontend\.env.local for Firebase configuration
echo • Visit http://localhost:3000 to start using the app

echo.
echo ✅ Development environment started successfully!
echo Press any key to close this window...
pause >nul
