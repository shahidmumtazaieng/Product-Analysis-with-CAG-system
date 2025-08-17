# 🚀 **EXACT DEPLOYMENT COMMANDS**

## **📁 FOLDER STRUCTURE FOR DEPLOYMENT**

### **Your Project Structure:**
```
tiktok-analytics-pro/
├── 📁 frontend/                 # ✅ Deploy to Vercel
├── 📁 Backend/                  # ✅ Deploy to Railway  
├── 📁 agentic_rag_system/      # ✅ Deploy with Backend
└── 📄 DEPLOYMENT_STRUCTURE.md   # ✅ This guide
```

## **🎯 WHAT TO DEPLOY WHERE**

### **📂 Frontend Deployment (Vercel)**
**Deploy this folder:** `frontend/`

**Contains:**
- ✅ Landing page (`page.tsx`)
- ✅ Authentication pages (`auth/`)
- ✅ Dashboard (`dashboard/`)
- ✅ TikTok Learning (`tools/tiktok-learning/`)
- ✅ Research Tools (`tools/analytics/`)
- ✅ YouTube verification UI
- ✅ All React components

### **📂 Backend Deployment (Railway)**
**Deploy these folders together:** `Backend/` + `agentic_rag_system/`

**Contains:**
- ✅ FastAPI application (`app.py`)
- ✅ User management (`user_management.py`)
- ✅ YouTube verification AI (`youtube_verification.py`)
- ✅ TikTok learning system (`tiktok_rag_integration.py`)
- ✅ Research tools (`research_tools_service.py`)
- ✅ AI agents (`agentic_rag_system/`)

## **🚀 STEP-BY-STEP DEPLOYMENT**

### **Step 1: Prepare Your Code**

#### **1.1 Create Deployment Structure**
```bash
# Make sure your folders are organized like this:
tiktok-analytics-pro/
├── frontend/
│   ├── src/
│   ├── package.json
│   └── next.config.js
├── Backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── Procfile
│   └── railway.json
└── agentic_rag_system/
    ├── agent/
    └── ingestion/
```

#### **1.2 Test Locally First**
```bash
# Test Frontend
cd frontend
npm install
npm run dev
# Should open http://localhost:3000

# Test Backend
cd ../Backend
pip install -r requirements.txt
uvicorn app:app --reload
# Should open http://localhost:8000
```

### **Step 2: Deploy Backend (Railway)**

#### **2.1 Install Railway CLI**
```bash
npm install -g @railway/cli
```

#### **2.2 Login to Railway**
```bash
railway login
```

#### **2.3 Deploy Backend**
```bash
# Navigate to your project root
cd tiktok-analytics-pro

# Initialize Railway project
railway init

# Select "Deploy from GitHub repo" or "Deploy from local directory"
# If local directory, it will deploy Backend/ and agentic_rag_system/ together

# Add PostgreSQL database
railway add postgresql

# Deploy
railway up
```

#### **2.4 Add Environment Variables in Railway Dashboard**
Go to Railway dashboard and add these variables:
```bash
ANTHROPIC_API_KEY=your_anthropic_key
GEMINI_API_KEY=your_gemini_key
OPENAI_API_KEY=your_openai_key
YOUTUBE_API_KEY=your_youtube_key
FIREBASE_PROJECT_ID=your_project_id
FIREBASE_PRIVATE_KEY_ID=your_key_id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nyour_key\n-----END PRIVATE KEY-----"
FIREBASE_CLIENT_EMAIL=your_service_account@project.iam.gserviceaccount.com
YOUTUBE_CHANNEL_NAME=Bilal Sirbuland
YOUTUBE_CHANNEL_HANDLE=@BilalSirbuland
YOUTUBE_CHANNEL_URL=https://www.youtube.com/@BilalSirbuland
APP_ENV=production
```

#### **2.5 Get Backend URL**
Railway will provide a URL like: `https://your-app-name.railway.app`

### **Step 3: Deploy Frontend (Vercel)**

#### **3.1 Install Vercel CLI**
```bash
npm install -g vercel
```

#### **3.2 Login to Vercel**
```bash
vercel login
```

#### **3.3 Deploy Frontend**
```bash
# Navigate to frontend folder
cd frontend

# Deploy to Vercel
vercel

# Follow prompts:
# - Set up and deploy? Yes
# - Which scope? Your account
# - Link to existing project? No
# - Project name: tiktok-analytics-pro
# - In which directory is your code located? ./
# - Want to override settings? No
```

#### **3.4 Add Environment Variables in Vercel Dashboard**
Go to Vercel dashboard → Your project → Settings → Environment Variables:
```bash
NEXT_PUBLIC_API_URL=https://your-backend.railway.app
NEXT_PUBLIC_FIREBASE_API_KEY=your_firebase_key
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your_project_id
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
NEXT_PUBLIC_FIREBASE_APP_ID=your_app_id
```

#### **3.5 Redeploy with Environment Variables**
```bash
vercel --prod
```

### **Step 4: Configure Custom Domain**

#### **4.1 Add Domain in Vercel**
1. Go to Vercel dashboard
2. Select your project
3. Go to Settings → Domains
4. Add your domain: `yourdomain.com`
5. Add www subdomain: `www.yourdomain.com`

#### **4.2 Configure DNS Records**
In your domain registrar (GoDaddy, Namecheap, etc.):
```bash
# For frontend (Vercel)
Type: A
Name: @
Value: 76.76.19.61

Type: CNAME
Name: www
Value: cname.vercel-dns.com

# For backend API (Railway)
Type: CNAME
Name: api
Value: your-app-name.railway.app
```

#### **4.3 Update API URL**
Update environment variable in Vercel:
```bash
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

## **🔧 ALTERNATIVE: ONE-COMMAND DEPLOYMENT**

### **Using GitHub Integration**

#### **1. Push to GitHub**
```bash
git add .
git commit -m "Ready for deployment"
git push origin main
```

#### **2. Connect Railway to GitHub**
1. Go to railway.app
2. "New Project" → "Deploy from GitHub repo"
3. Select your repository
4. Railway will auto-detect Backend folder
5. Add environment variables
6. Deploy

#### **3. Connect Vercel to GitHub**
1. Go to vercel.com
2. "New Project" → "Import Git Repository"
3. Select your repository
4. Set root directory to `frontend`
5. Add environment variables
6. Deploy

## **📋 DEPLOYMENT VERIFICATION**

### **✅ Check These URLs Work:**
```bash
# Frontend
✅ https://yourdomain.com (Landing page)
✅ https://yourdomain.com/auth/signin (Sign in)
✅ https://yourdomain.com/dashboard (Dashboard)

# Backend API
✅ https://api.yourdomain.com/health (Health check)
✅ https://api.yourdomain.com/docs (API documentation)
```

### **✅ Test Complete User Flow:**
1. Sign up for account
2. YouTube verification (Bilal Sirbuland)
3. Access TikTok learning
4. Configure APIs for research tools
5. Use research tools

## **🚨 TROUBLESHOOTING**

### **Common Issues:**

#### **Backend Not Starting**
```bash
# Check Railway logs:
railway logs

# Common fixes:
- Check environment variables
- Verify requirements.txt
- Check Procfile syntax
```

#### **Frontend Build Errors**
```bash
# Check Vercel logs in dashboard
# Common fixes:
- Check TypeScript errors
- Verify environment variables
- Check import paths
```

#### **CORS Errors**
```bash
# Update Backend/app.py CORS settings:
allow_origins=["https://yourdomain.com", "https://www.yourdomain.com"]
```

## **🎉 DEPLOYMENT COMPLETE**

After successful deployment, you'll have:

✅ **Frontend**: https://yourdomain.com  
✅ **Backend API**: https://api.yourdomain.com  
✅ **TikTok Learning**: Working with Bilal Sirbuland verification  
✅ **Research Tools**: Working with user APIs  
✅ **Database**: PostgreSQL on Railway  
✅ **Authentication**: Firebase integration  
✅ **Custom Domain**: Professional appearance  

**Your TikTok Analytics Pro platform is now live!** 🚀
