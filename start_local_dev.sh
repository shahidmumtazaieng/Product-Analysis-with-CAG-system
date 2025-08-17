#!/bin/bash

# 🚀 TikTok Analytics Pro - Local Development Startup Script
# This script starts both backend and frontend in the correct order

echo "🚀 Starting TikTok Analytics Pro Local Development Environment"
echo "============================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if port is in use
port_in_use() {
    lsof -i :$1 >/dev/null 2>&1
}

echo -e "${BLUE}Step 1: Checking prerequisites...${NC}"

# Check Node.js
if command_exists node; then
    NODE_VERSION=$(node --version)
    echo -e "${GREEN}✅ Node.js found: $NODE_VERSION${NC}"
else
    echo -e "${RED}❌ Node.js not found. Please install Node.js 18+ from nodejs.org${NC}"
    exit 1
fi

# Check Python
if command_exists python3; then
    PYTHON_VERSION=$(python3 --version)
    echo -e "${GREEN}✅ Python found: $PYTHON_VERSION${NC}"
elif command_exists python; then
    PYTHON_VERSION=$(python --version)
    echo -e "${GREEN}✅ Python found: $PYTHON_VERSION${NC}"
else
    echo -e "${RED}❌ Python not found. Please install Python 3.9+ from python.org${NC}"
    exit 1
fi

# Check PostgreSQL
if command_exists psql; then
    POSTGRES_VERSION=$(psql --version)
    echo -e "${GREEN}✅ PostgreSQL found: $POSTGRES_VERSION${NC}"
else
    echo -e "${YELLOW}⚠️  PostgreSQL not found. Please install PostgreSQL 14+ from postgresql.org${NC}"
fi

echo -e "\n${BLUE}Step 2: Checking project structure...${NC}"

# Check if we're in the right directory
if [ ! -d "Backend" ] || [ ! -d "frontend" ]; then
    echo -e "${RED}❌ Please run this script from the project root directory${NC}"
    echo -e "${YELLOW}Expected structure:${NC}"
    echo "  tiktok-analytics-pro/"
    echo "  ├── Backend/"
    echo "  ├── frontend/"
    echo "  └── start_local_dev.sh (this script)"
    exit 1
fi

echo -e "${GREEN}✅ Project structure looks good${NC}"

echo -e "\n${BLUE}Step 3: Checking environment files...${NC}"

# Check backend .env
if [ -f "Backend/.env" ]; then
    echo -e "${GREEN}✅ Backend .env file found${NC}"
else
    echo -e "${YELLOW}⚠️  Backend .env file not found${NC}"
    echo -e "${YELLOW}Creating from template...${NC}"
    if [ -f "Backend/.env.example" ]; then
        cp Backend/.env.example Backend/.env
        echo -e "${YELLOW}📝 Please edit Backend/.env with your API keys${NC}"
    else
        echo -e "${RED}❌ Backend/.env.example not found${NC}"
    fi
fi

# Check frontend .env.local
if [ -f "frontend/.env.local" ]; then
    echo -e "${GREEN}✅ Frontend .env.local file found${NC}"
else
    echo -e "${YELLOW}⚠️  Frontend .env.local file not found${NC}"
    echo -e "${YELLOW}Creating basic configuration...${NC}"
    cat > frontend/.env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_api_key
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_firebase_project_id
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
EOF
    echo -e "${YELLOW}📝 Please edit frontend/.env.local with your Firebase config${NC}"
fi

echo -e "\n${BLUE}Step 4: Checking ports...${NC}"

# Check if ports are available
if port_in_use 8000; then
    echo -e "${YELLOW}⚠️  Port 8000 is in use (Backend)${NC}"
    echo -e "${YELLOW}Please stop the service using port 8000 or change the backend port${NC}"
fi

if port_in_use 3000; then
    echo -e "${YELLOW}⚠️  Port 3000 is in use (Frontend)${NC}"
    echo -e "${YELLOW}Please stop the service using port 3000 or change the frontend port${NC}"
fi

echo -e "\n${BLUE}Step 5: Installing dependencies...${NC}"

# Install backend dependencies
echo -e "${YELLOW}Installing backend dependencies...${NC}"
cd Backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating Python virtual environment...${NC}"
    python3 -m venv venv || python -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate

# Install requirements
if [ -f "requirements.txt" ]; then
    echo -e "${YELLOW}Installing Python packages...${NC}"
    pip install -r requirements.txt
else
    echo -e "${RED}❌ requirements.txt not found in Backend directory${NC}"
    exit 1
fi

cd ..

# Install frontend dependencies
echo -e "${YELLOW}Installing frontend dependencies...${NC}"
cd frontend

if [ -f "package.json" ]; then
    echo -e "${YELLOW}Installing Node.js packages...${NC}"
    npm install
else
    echo -e "${RED}❌ package.json not found in frontend directory${NC}"
    exit 1
fi

cd ..

echo -e "\n${GREEN}✅ Dependencies installed successfully${NC}"

echo -e "\n${BLUE}Step 6: Starting services...${NC}"

# Function to start backend
start_backend() {
    echo -e "${YELLOW}Starting Backend (FastAPI)...${NC}"
    cd Backend
    source venv/bin/activate
    uvicorn app:app --reload --host 0.0.0.0 --port 8000
}

# Function to start frontend
start_frontend() {
    sleep 5  # Wait for backend to start
    echo -e "${YELLOW}Starting Frontend (Next.js)...${NC}"
    cd frontend
    npm run dev
}

# Start backend in background
start_backend &
BACKEND_PID=$!

# Start frontend in background
start_frontend &
FRONTEND_PID=$!

echo -e "\n${GREEN}🚀 Services starting...${NC}"
echo -e "${GREEN}Backend PID: $BACKEND_PID${NC}"
echo -e "${GREEN}Frontend PID: $FRONTEND_PID${NC}"

echo -e "\n${BLUE}📱 Access URLs:${NC}"
echo -e "${GREEN}🎨 Frontend: http://localhost:3000${NC}"
echo -e "${GREEN}⚙️  Backend API: http://localhost:8000${NC}"
echo -e "${GREEN}📚 API Docs: http://localhost:8000/docs${NC}"

echo -e "\n${YELLOW}💡 Tips:${NC}"
echo -e "• Press Ctrl+C to stop both services"
echo -e "• Check Backend/.env for API key configuration"
echo -e "• Check frontend/.env.local for Firebase configuration"
echo -e "• Visit http://localhost:3000 to start using the app"

echo -e "\n${BLUE}🔍 Monitoring services...${NC}"
echo -e "${YELLOW}Waiting for services to start...${NC}"

# Wait for user to stop
wait
