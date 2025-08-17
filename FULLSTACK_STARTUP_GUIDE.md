# 🚀 Full-Stack RAG Product Analysis System - Startup Guide

This guide will help you run your complete full-stack application with both Backend (Python/FastAPI) and Frontend (Next.js) components.

## 📋 Prerequisites

### Required Software:
- ✅ Python 3.11+ (you have Python 3.13)
- ✅ Node.js 18+ and npm/yarn
- ✅ Git
- ✅ PowerShell/Command Prompt

### API Keys Needed:
- 🔑 OpenAI API Key (for LLM and embeddings)
- 🔑 Google Gemini API Key (optional backup LLM)
- 🔑 Bright Data API Key (for web scraping)
- 🔑 Firebase Configuration (for database and authentication)

## 🏗️ Project Structure

```
D:\MCP\final TTS GPT\
├── Backend/                    # Python FastAPI Backend
│   ├── .venv/                 # Virtual environment (✅ activated)
│   ├── api_key_management.py  # Secure API key handling
│   ├── conversational_rag_system.py  # RAG conversational AI
│   ├── product_analysis_tools.py     # Analysis framework
│   ├── specialized_agents.py         # Data processing agents  
│   ├── bright_data_integration.py    # Web scraping integration
│   ├── app.py                        # Main FastAPI application
│   └── test_integration.py          # Integration tests (✅ passing)
│
└── TTS-Sirbuland-GPT/        # Next.js Frontend
    ├── src/                   # React components and pages
    ├── package.json          # Frontend dependencies
    └── firebase-config.js    # Firebase configuration
```

## 🎯 Step-by-Step Startup Instructions

### Phase 1: Backend Setup & Start

#### 1. Navigate to Backend Directory
```powershell
cd "D:\MCP\final TTS GPT\Backend"
```

#### 2. Activate Virtual Environment (if not already activated)
```powershell
.venv\Scripts\Activate.ps1
```

#### 3. Install/Update Dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt

# If requirements.txt doesn't exist, install core dependencies:
pip install fastapi uvicorn python-multipart
pip install langchain-community langchain-core langchain-text-splitters
pip install langchain-mcp-adapters langgraph
pip install openai google-generativeai
pip install faiss-cpu pandas cryptography
pip install firebase-admin python-dotenv
```

#### 4. Create Environment Configuration
Create a `.env` file in the Backend directory:

```env
# API Keys
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
BRIGHT_DATA_API_KEY=your_bright_data_key_here

# Company API Keys (fallback)
COMPANY_OPENAI_API_KEY=company_openai_key_here
COMPANY_GEMINI_API_KEY=company_gemini_key_here
COMPANY_BRIGHT_DATA_API_KEY=company_bright_data_key_here

# Security
ENCRYPTION_KEY_PATH=encryption_key.key
SECRET_KEY=your_super_secret_key_for_jwt

# Database
FIREBASE_SERVICE_ACCOUNT_PATH=path_to_firebase_service_account.json

# Server Configuration
HOST=127.0.0.1
PORT=8000
DEBUG=True
```

#### 5. Start Backend Server
```powershell
# Option 1: Using uvicorn directly
uvicorn app:app --host 127.0.0.1 --port 8000 --reload

# Option 2: If you have a main.py or run.py
python app.py
```

🎉 **Backend should now be running at:** `http://127.0.0.1:8000`

### Phase 2: Frontend Setup & Start

#### 1. Open New Terminal and Navigate to Frontend
```powershell
cd "D:\MCP\final TTS GPT\TTS-Sirbuland-GPT"
```

#### 2. Install Node Dependencies
```powershell
npm install
# or if you prefer yarn:
# yarn install
```

#### 3. Configure Environment Variables
Create `.env.local` file in the TTS-Sirbuland-GPT directory:

```env
# Backend API Configuration
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
NEXT_PUBLIC_API_TIMEOUT=30000

# Firebase Configuration (from your firebase-config.js)
NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_api_key
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_project_id
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your_project.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id

# Development
NODE_ENV=development
```

#### 4. Start Frontend Development Server
```powershell
npm run dev
# or with yarn:
# yarn dev
```

🎉 **Frontend should now be running at:** `http://localhost:3000`

## ✅ Verification Steps

### 1. Check Backend Health
Open browser to `http://127.0.0.1:8000/docs` - you should see FastAPI's automatic API documentation.

### 2. Check Frontend
Open browser to `http://localhost:3000` - you should see your React application.

### 3. Test Integration
- Frontend should be able to communicate with Backend API
- Try creating a test user account
- Attempt a product analysis to verify the full pipeline

### 4. Run Integration Tests (Optional)
In Backend terminal:
```powershell
python test_integration.py
```
Should show: "🎉 RAG Product Analysis System - Integration Tests PASSED!"

## 🔧 Common Issues & Solutions

### Backend Issues:

**Issue:** `ModuleNotFoundError`
```powershell
# Solution: Install missing package
pip install package_name
```

**Issue:** `Port already in use`
```powershell
# Solution: Use different port
uvicorn app:app --host 127.0.0.1 --port 8001 --reload
```

**Issue:** `Firebase connection failed`
- Verify your Firebase service account key path in `.env`
- Ensure Firebase project is properly configured

### Frontend Issues:

**Issue:** `npm install fails`
```powershell
# Solution: Clear cache and retry
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

**Issue:** `API connection failed`
- Verify Backend is running on correct port
- Check `NEXT_PUBLIC_API_BASE_URL` in `.env.local`
- Ensure no CORS issues (Backend should allow localhost:3000)

## 🛠️ Development Workflow

### Daily Development Startup:
1. **Terminal 1 (Backend):**
   ```powershell
   cd "D:\MCP\final TTS GPT\Backend"
   .venv\Scripts\Activate.ps1
   uvicorn app:app --host 127.0.0.1 --port 8000 --reload
   ```

2. **Terminal 2 (Frontend):**
   ```powershell
   cd "D:\MCP\final TTS GPT\TTS-Sirbuland-GPT"
   npm run dev
   ```

### Testing Changes:
- Backend changes: Auto-reload with `--reload` flag
- Frontend changes: Hot reload automatically
- Run integration tests: `python test_integration.py`

## 📊 Monitoring & Logs

### Backend Logs:
- FastAPI logs appear in terminal
- Check `uvicorn` output for request/response info
- Integration test logs show component status

### Frontend Logs:
- Next.js logs in terminal
- Browser DevTools for client-side issues
- Network tab for API call debugging

## 🚀 Production Deployment

For production deployment, refer to:
- `DEPLOYMENT_COMMANDS.md`
- `DEPLOYMENT_STRUCTURE.md`
- `LOCAL_DEVELOPMENT_GUIDE.md`

## 📞 Support

If you encounter issues:
1. Check this guide first
2. Review the specific error messages
3. Verify all environment variables are set
4. Ensure all dependencies are installed
5. Run integration tests to verify system health

---

**🎉 Your RAG Product Analysis System is now ready to analyze products and provide intelligent insights!**
