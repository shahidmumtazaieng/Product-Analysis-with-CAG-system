# 🚀 **TIKTOK ANALYTICS PRO - LOCAL DEVELOPMENT GUIDE**

Complete step-by-step guide to run your TikTok Analytics Pro application locally on your computer.

## **📋 SYSTEM REQUIREMENTS**

### **💻 Software Prerequisites**
```bash
✅ Node.js 18+ (for frontend)
✅ Python 3.9+ (for backend)
✅ PostgreSQL 14+ (for database)
✅ Git (for version control)
✅ Code editor (VS Code recommended)
```

### **🔧 Installation Commands**
```bash
# Check if already installed
node --version    # Should be 18+
python --version  # Should be 3.9+
psql --version    # Should be 14+
git --version     # Any recent version

# Install if missing:
# Node.js: Download from nodejs.org
# Python: Download from python.org
# PostgreSQL: Download from postgresql.org
# Git: Download from git-scm.com
```

## **🔑 REQUIRED API KEYS & SERVICES**

### **🎯 Essential APIs (Required)**
```bash
1. 🤖 ANTHROPIC_API_KEY
   - Purpose: YouTube verification AI + Research analysis
   - Get from: https://console.anthropic.com/
   - Cost: Pay-per-use
   - Required for: User verification + Research tools

2. 🧠 GEMINI_API_KEY  
   - Purpose: TikTok Learning system (FREE for users)
   - Get from: https://makersuite.google.com/app/apikey
   - Cost: You pay (owner cost)
   - Required for: TikTok Learning agents

3. 🔥 FIREBASE PROJECT
   - Purpose: User authentication + file storage
   - Get from: https://console.firebase.google.com/
   - Cost: Free tier available
   - Required for: User management

4. 🎥 YOUTUBE_API_KEY
   - Purpose: Channel verification + live integration
   - Get from: https://console.cloud.google.com/
   - Cost: Free tier (10K requests/day)
   - Required for: YouTube verification
```

### **🔧 Optional APIs (Enhanced Features)**
```bash
5. 🤖 OPENAI_API_KEY
   - Purpose: Embeddings + fallback AI
   - Get from: https://platform.openai.com/api-keys
   - Cost: Pay-per-use
   - Required for: Enhanced embeddings

6. 🌐 BRIGHT_DATA_API_KEY (User's API)
   - Purpose: Real-time e-commerce data scraping
   - Get from: https://brightdata.com/
   - Cost: User pays for their own
   - Required for: Research tools functionality
```

## **📁 PROJECT STRUCTURE**
```
tiktok-analytics-pro/
├── 📁 frontend/                    # Next.js React Application
├── 📁 Backend/                     # FastAPI Python Application
├── 📁 agentic_rag_system/         # TikTok Learning AI System
├── 📄 LOCAL_DEVELOPMENT_GUIDE.md  # This guide
└── 📄 README.md                   # Project overview
```

## **🗄️ DATABASE SETUP**

### **Step 1: Install PostgreSQL**
```bash
# Windows: Download installer from postgresql.org
# macOS: brew install postgresql
# Ubuntu: sudo apt install postgresql postgresql-contrib

# Start PostgreSQL service
# Windows: Starts automatically
# macOS: brew services start postgresql
# Ubuntu: sudo systemctl start postgresql
```

### **Step 2: Create Database**
```bash
# Connect to PostgreSQL
psql -U postgres

# Create database and enable vector extension
CREATE DATABASE tiktok_learning;
\c tiktok_learning;
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

### **Step 3: Set Database Password**
```bash
# Set password for postgres user
psql -U postgres
ALTER USER postgres PASSWORD 'your_secure_password';
\q
```

## **⚙️ BACKEND SETUP**

### **Step 1: Navigate to Backend**
```bash
cd Backend
```

### **Step 2: Create Virtual Environment**
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### **Step 3: Install Dependencies**
```bash
# Install all required packages
pip install -r requirements.txt

# If requirements.txt doesn't exist, install manually:
pip install fastapi uvicorn
pip install asyncpg psycopg2-binary
pip install anthropic google-generativeai openai
pip install firebase-admin
pip install sentence-transformers
pip install python-dotenv
pip install pydantic-ai
pip install neo4j
pip install google-api-python-client
pip install yt-dlp openai-whisper
pip install aiofiles python-multipart
```

### **Step 4: Environment Configuration**
```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your API keys
nano .env  # or use your preferred editor
```

### **Step 5: Environment Variables (.env)**
```bash
# === Core API Keys ===
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
YOUTUBE_API_KEY=your_youtube_api_key_here

# === Database Configuration ===
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=tiktok_learning
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# === Firebase Configuration ===
FIREBASE_PROJECT_ID=your_firebase_project_id
FIREBASE_PRIVATE_KEY_ID=your_firebase_private_key_id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY_HERE\n-----END PRIVATE KEY-----"
FIREBASE_CLIENT_EMAIL=firebase-adminsdk-xxxxx@your-project.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=your_firebase_client_id
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token

# === YouTube Channel Configuration (Bilal Sirbuland) ===
YOUTUBE_CHANNEL_ID=UCYourActualChannelId
YOUTUBE_CHANNEL_NAME=Bilal Sirbuland
YOUTUBE_CHANNEL_HANDLE=@BilalSirbuland
YOUTUBE_CHANNEL_URL=https://www.youtube.com/@BilalSirbuland
YOUTUBE_SUBSCRIBER_COUNT=104000
YOUTUBE_VIDEO_COUNT=132
YOUTUBE_DESCRIPTION=TikTok Shop Mastery (UK & USA)

# === Neo4j Configuration (Optional) ===
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_neo4j_password

# === Application Settings ===
APP_ENV=development
DEBUG=true
LOG_LEVEL=INFO
```

## **🎨 FRONTEND SETUP**

### **Step 1: Navigate to Frontend**
```bash
# Open new terminal and navigate to frontend
cd frontend
```

### **Step 2: Install Dependencies**
```bash
# Install Node.js packages
npm install

# If package.json doesn't exist, install manually:
npm install next@latest react@latest react-dom@latest
npm install @types/node @types/react @types/react-dom typescript
npm install tailwindcss @tailwindcss/forms @tailwindcss/typography
npm install lucide-react
npm install firebase
npm install @radix-ui/react-dialog @radix-ui/react-dropdown-menu
npm install class-variance-authority clsx tailwind-merge
```

### **Step 3: Environment Configuration**
```bash
# Create frontend environment file
touch .env.local

# Add frontend environment variables
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_api_key" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_firebase_project_id" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id" >> .env.local
echo "NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id" >> .env.local
```

## **🚀 RUNNING THE APPLICATION**

### **🎯 STARTUP ORDER (IMPORTANT!)**

#### **Terminal 1: Start Backend First**
```bash
# Navigate to Backend directory
cd Backend

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Start FastAPI server
uvicorn app:app --reload --host 0.0.0.0 --port 8000

# You should see:
# INFO: Uvicorn running on http://0.0.0.0:8000
# INFO: Application startup complete
```

#### **Terminal 2: Start Frontend Second**
```bash
# Navigate to frontend directory
cd frontend

# Start Next.js development server
npm run dev

# You should see:
# ▲ Next.js 14.x.x
# - Local: http://localhost:3000
# - Ready in 2.1s
```

#### **Terminal 3: Test System (Optional)**
```bash
# Navigate to Backend directory
cd Backend

# Activate virtual environment
source venv/bin/activate  # or venv\Scripts\activate

# Run system tests
python test_channel_integration.py

# Extract YouTube channel ID (if you have YouTube API key)
python extract_channel_id.py
```

## **🌐 ACCESS URLS**

### **✅ Application URLs**
```bash
🎨 Frontend Application: http://localhost:3000
⚙️ Backend API: http://localhost:8000
📚 API Documentation: http://localhost:8000/docs
🔍 API Health Check: http://localhost:8000/health
```

### **✅ Test Pages**
```bash
🏠 Landing Page: http://localhost:3000
🔐 Sign In: http://localhost:3000/auth/signin
📝 Sign Up: http://localhost:3000/auth/signup
🎥 YouTube Verification: http://localhost:3000/auth/authorization
📊 Dashboard: http://localhost:3000/dashboard
🤖 TikTok Learning: http://localhost:3000/tools/tiktok-learning
📈 Research Tools: http://localhost:3000/tools/analytics
```

## **🔧 TROUBLESHOOTING**

### **❌ Common Issues & Solutions**

#### **1. Backend Won't Start**
```bash
# Error: ModuleNotFoundError
Solution: pip install -r requirements.txt

# Error: Database connection failed
Solution: Check PostgreSQL is running and credentials in .env

# Error: API key invalid
Solution: Verify API keys in .env file
```

#### **2. Frontend Won't Start**
```bash
# Error: Module not found
Solution: npm install

# Error: Environment variables missing
Solution: Check .env.local file exists with correct variables

# Error: API connection failed
Solution: Ensure backend is running on port 8000
```

#### **3. Database Issues**
```bash
# Error: Database doesn't exist
Solution: CREATE DATABASE tiktok_learning;

# Error: Vector extension missing
Solution: CREATE EXTENSION vector;

# Error: Connection refused
Solution: Start PostgreSQL service
```

## **📋 DEVELOPMENT CHECKLIST**

### **✅ Before Starting Development**
- [ ] All software installed (Node.js, Python, PostgreSQL)
- [ ] All API keys obtained and configured
- [ ] Database created with vector extension
- [ ] Backend virtual environment activated
- [ ] Frontend dependencies installed
- [ ] Environment variables configured

### **✅ Daily Development Workflow**
```bash
# 1. Start PostgreSQL (if not auto-starting)
# 2. Terminal 1: Start Backend
cd Backend && source venv/bin/activate && uvicorn app:app --reload

# 3. Terminal 2: Start Frontend  
cd frontend && npm run dev

# 4. Open browser: http://localhost:3000
# 5. Test features and develop
```

### **✅ Testing Checklist**
- [ ] Backend API responds at http://localhost:8000/health
- [ ] Frontend loads at http://localhost:3000
- [ ] User can sign up/sign in
- [ ] YouTube verification works (with Bilal Sirbuland channel)
- [ ] TikTok learning system responds
- [ ] Research tools require API configuration
- [ ] Database connections working

## **🎉 SUCCESS INDICATORS**

### **✅ System Running Successfully When:**
1. **Backend**: Returns "healthy" at http://localhost:8000/health
2. **Frontend**: Loads landing page at http://localhost:3000
3. **Database**: Connects without errors
4. **APIs**: Respond to test requests
5. **Authentication**: Firebase login works
6. **TikTok Learning**: Chat interface responds
7. **Research Tools**: Shows API configuration requirement

## **📞 GETTING HELP**

### **🔍 Debug Information**
```bash
# Check backend logs
tail -f Backend/logs/app.log

# Check frontend console
# Open browser dev tools (F12) → Console tab

# Test API endpoints
curl http://localhost:8000/health
curl http://localhost:8000/api/auth/youtube-verification-info
```

### **📚 Useful Commands**
```bash
# Restart backend
cd Backend && uvicorn app:app --reload

# Restart frontend
cd frontend && npm run dev

# Check Python packages
pip list

# Check Node packages
npm list

# Database connection test
psql -U postgres -d tiktok_learning -c "SELECT version();"
```

**Your TikTok Analytics Pro application is now ready for local development!** 🚀

## **🎯 QUICK START SUMMARY**

### **⚡ 3-Step Quick Start**
```bash
# Step 1: Start Backend (Terminal 1)
cd Backend && source venv/bin/activate && uvicorn app:app --reload

# Step 2: Start Frontend (Terminal 2)
cd frontend && npm run dev

# Step 3: Open Browser
# Visit: http://localhost:3000
```

### **🔑 Essential API Keys Needed**
```bash
✅ ANTHROPIC_API_KEY (Required - YouTube verification)
✅ GEMINI_API_KEY (Required - TikTok learning)
✅ FIREBASE_PROJECT_ID + credentials (Required - Authentication)
✅ YOUTUBE_API_KEY (Required - Channel verification)
❓ BRIGHT_DATA_API_KEY (Optional - Users provide their own)
```

### **📱 Test Your Setup**
1. **Backend Health**: http://localhost:8000/health
2. **Frontend Landing**: http://localhost:3000
3. **Sign Up Flow**: Create test account
4. **YouTube Verification**: Test with Bilal Sirbuland channel
5. **TikTok Learning**: Test chat interface
6. **Research Tools**: Verify API requirement message

**Next Steps:**
1. Follow the startup order above
2. Test all features locally
3. Configure your API keys
4. Start developing and customizing
5. Prepare for production deployment
