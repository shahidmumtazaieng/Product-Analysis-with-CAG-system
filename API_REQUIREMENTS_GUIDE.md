# 🔑 **API REQUIREMENTS & SETUP GUIDE**

Complete guide for all API keys and services required for TikTok Analytics Pro.

## **📊 API OVERVIEW**

### **🎯 Required APIs (Must Have)**
| API | Purpose | Cost Model | Required For |
|-----|---------|------------|--------------|
| 🤖 **Anthropic Claude** | YouTube verification AI | Pay-per-use | User verification |
| 🧠 **Google Gemini** | TikTok learning system | Pay-per-use | TikTok learning |
| 🔥 **Firebase** | Authentication & storage | Free tier + usage | User management |
| 🎥 **YouTube Data API** | Channel verification | Free tier | YouTube integration |

### **🔧 Optional APIs (Enhanced Features)**
| API | Purpose | Cost Model | Required For |
|-----|---------|------------|--------------|
| 🤖 **OpenAI** | Embeddings & fallback | Pay-per-use | Enhanced features |
| 🌐 **Bright Data** | E-commerce scraping | User pays own | Research tools |

## **🔑 DETAILED API SETUP**

### **1. 🤖 ANTHROPIC CLAUDE API**

#### **Purpose & Usage**
```bash
✅ YouTube verification AI (analyzes screenshots)
✅ Research tools analysis (user's data analysis)
✅ Content moderation and safety
✅ Advanced reasoning for complex queries
```

#### **Setup Instructions**
```bash
1. Go to: https://console.anthropic.com/
2. Create account or sign in
3. Navigate to "API Keys"
4. Click "Create Key"
5. Name: "TikTok Analytics Pro"
6. Copy the key (starts with sk-ant-...)
7. Add to .env: ANTHROPIC_API_KEY=sk-ant-your-key-here
```

#### **Cost Estimation**
```bash
Model: Claude-3.5-Sonnet
Input: $3 per 1M tokens
Output: $15 per 1M tokens

Estimated monthly cost for 1000 users:
- YouTube verifications: ~$10-20/month
- Research analysis: ~$50-100/month
Total: ~$60-120/month
```

#### **Rate Limits**
```bash
Tier 1: 5 requests/minute, 25,000 tokens/day
Tier 2: 50 requests/minute, 250,000 tokens/day
Tier 3: 500 requests/minute, 2.5M tokens/day
```

### **2. 🧠 GOOGLE GEMINI API**

#### **Purpose & Usage**
```bash
✅ TikTok learning system (FREE for users)
✅ 5 AI agents for TikTok education
✅ Agentic RAG system
✅ Knowledge graph processing
```

#### **Setup Instructions**
```bash
1. Go to: https://makersuite.google.com/app/apikey
2. Sign in with Google account
3. Click "Create API Key"
4. Select existing project or create new
5. Copy the key
6. Add to .env: GEMINI_API_KEY=your-gemini-key-here
```

#### **Cost Estimation**
```bash
Model: Gemini-1.5-Pro
Input: $1.25 per 1M tokens
Output: $5 per 1M tokens

Estimated monthly cost for 1000 users:
- TikTok learning queries: ~$30-60/month
- Knowledge processing: ~$20-40/month
Total: ~$50-100/month (YOU pay this)
```

#### **Rate Limits**
```bash
Free tier: 15 requests/minute
Paid tier: 1000 requests/minute
Daily limit: 1500 requests/day (free)
```

### **3. 🔥 FIREBASE AUTHENTICATION**

#### **Purpose & Usage**
```bash
✅ User registration and login
✅ Email verification
✅ Password reset
✅ File upload storage
✅ User session management
```

#### **Setup Instructions**
```bash
1. Go to: https://console.firebase.google.com/
2. Click "Create a project"
3. Project name: "tiktok-analytics-pro"
4. Enable Google Analytics (optional)
5. Go to "Authentication" → "Get started"
6. Enable "Email/Password" provider
7. Go to "Project settings" → "Service accounts"
8. Click "Generate new private key"
9. Download JSON file
10. Extract credentials for .env file
```

#### **Environment Variables**
```bash
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY_ID=your-private-key-id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nYOUR_KEY\n-----END PRIVATE KEY-----"
FIREBASE_CLIENT_EMAIL=firebase-adminsdk-xxxxx@your-project.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=your-client-id
```

#### **Cost Estimation**
```bash
Authentication: Free up to 50,000 MAU
Storage: $0.026/GB/month
Bandwidth: $0.12/GB

Estimated monthly cost for 1000 users:
- Authentication: Free
- File storage: ~$5-15/month
Total: ~$5-15/month
```

### **4. 🎥 YOUTUBE DATA API**

#### **Purpose & Usage**
```bash
✅ Channel verification (Bilal Sirbuland)
✅ Subscriber count validation
✅ Channel information retrieval
✅ Video metadata (optional)
```

#### **Setup Instructions**
```bash
1. Go to: https://console.cloud.google.com/
2. Create new project or select existing
3. Enable "YouTube Data API v3"
4. Go to "Credentials" → "Create Credentials" → "API Key"
5. Copy the API key
6. Add to .env: YOUTUBE_API_KEY=your-youtube-key-here
```

#### **Cost Estimation**
```bash
Free tier: 10,000 units/day
Channel verification: 1 unit per request

Estimated daily usage for 1000 users:
- Channel verifications: ~100-200 units/day
- Well within free tier limits
Total: FREE
```

#### **Rate Limits**
```bash
Quota: 10,000 units/day (free)
Requests: 100 requests/100 seconds/user
```

### **5. 🤖 OPENAI API (Optional)**

#### **Purpose & Usage**
```bash
✅ Text embeddings for search
✅ Fallback AI model
✅ Enhanced text processing
✅ Backup for other AI services
```

#### **Setup Instructions**
```bash
1. Go to: https://platform.openai.com/api-keys
2. Sign in or create account
3. Click "Create new secret key"
4. Name: "TikTok Analytics Pro"
5. Copy the key (starts with sk-...)
6. Add to .env: OPENAI_API_KEY=sk-your-key-here
```

#### **Cost Estimation**
```bash
GPT-4: $30 per 1M input tokens, $60 per 1M output tokens
Embeddings: $0.10 per 1M tokens

Estimated monthly cost for 1000 users:
- Embeddings: ~$10-20/month
- Fallback queries: ~$20-40/month
Total: ~$30-60/month
```

### **6. 🌐 BRIGHT DATA API (User's Own)**

#### **Purpose & Usage**
```bash
✅ Real-time e-commerce data scraping
✅ Amazon, eBay, Walmart, TikTok Shop data
✅ Product research and analysis
✅ Market gap identification
```

#### **User Setup Instructions**
```bash
Users need to:
1. Go to: https://brightdata.com/
2. Create account
3. Subscribe to Web Scraper API
4. Get API token
5. Add to their profile in your app
```

#### **Cost Model**
```bash
Users pay their own costs:
- Starter: $500/month for 151K requests
- Growth: $1,000/month for 347K requests
- Business: Custom pricing

Your app doesn't pay for this - users provide their own API keys
```

## **💰 TOTAL COST BREAKDOWN**

### **🏢 Your Monthly Costs (Platform Owner)**
```bash
Essential APIs (Required):
├── Anthropic Claude: $60-120/month
├── Google Gemini: $50-100/month  
├── Firebase: $5-15/month
└── YouTube API: FREE

Optional APIs:
└── OpenAI: $30-60/month

Total Monthly Cost: $115-235/month for 1000 users
Cost per user: $0.12-0.24/month
```

### **👤 User Costs (Optional)**
```bash
Research Tools (Optional):
└── Bright Data API: $500+/month (user pays)

Users only pay if they want research tools.
TikTok learning is FREE for users.
```

## **🔧 ENVIRONMENT CONFIGURATION**

### **Complete .env Template**
```bash
# === Core AI APIs ===
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here
GEMINI_API_KEY=your-gemini-key-here
OPENAI_API_KEY=sk-your-openai-key-here
YOUTUBE_API_KEY=your-youtube-key-here

# === Firebase Authentication ===
FIREBASE_PROJECT_ID=your-project-id
FIREBASE_PRIVATE_KEY_ID=your-private-key-id
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY_HERE\n-----END PRIVATE KEY-----"
FIREBASE_CLIENT_EMAIL=firebase-adminsdk-xxxxx@your-project.iam.gserviceaccount.com
FIREBASE_CLIENT_ID=your-client-id
FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth
FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token

# === YouTube Channel (Bilal Sirbuland) ===
YOUTUBE_CHANNEL_ID=UCYourActualChannelId
YOUTUBE_CHANNEL_NAME=Bilal Sirbuland
YOUTUBE_CHANNEL_HANDLE=@BilalSirbuland
YOUTUBE_CHANNEL_URL=https://www.youtube.com/@BilalSirbuland
YOUTUBE_SUBSCRIBER_COUNT=104000
YOUTUBE_VIDEO_COUNT=132

# === Database ===
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=tiktok_learning
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# === Application ===
APP_ENV=development
DEBUG=true
LOG_LEVEL=INFO
```

## **🚀 API TESTING**

### **Test Commands**
```bash
# Test Anthropic API
curl -X POST https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"claude-3-sonnet-20240229","max_tokens":10,"messages":[{"role":"user","content":"Hello"}]}'

# Test Gemini API
curl -X POST "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=$GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"contents":[{"parts":[{"text":"Hello"}]}]}'

# Test YouTube API
curl "https://www.googleapis.com/youtube/v3/channels?part=snippet&forUsername=BilalSirbuland&key=$YOUTUBE_API_KEY"
```

## **📋 API SETUP CHECKLIST**

### **✅ Required APIs**
- [ ] Anthropic Claude API key obtained
- [ ] Google Gemini API key obtained  
- [ ] Firebase project created and configured
- [ ] YouTube Data API enabled and key obtained
- [ ] All keys added to .env file
- [ ] APIs tested and working

### **✅ Optional APIs**
- [ ] OpenAI API key obtained (optional)
- [ ] Bright Data account created (for testing)
- [ ] All optional keys added to .env file

### **✅ Configuration**
- [ ] Environment variables properly formatted
- [ ] Firebase service account JSON downloaded
- [ ] YouTube channel ID extracted
- [ ] Database credentials configured
- [ ] All services tested locally

## **🎯 SUCCESS VERIFICATION**

### **✅ Your APIs Are Working When:**
1. **Anthropic**: YouTube verification analyzes screenshots
2. **Gemini**: TikTok learning chat responds
3. **Firebase**: Users can sign up and sign in
4. **YouTube**: Channel verification shows Bilal Sirbuland info
5. **OpenAI**: Embeddings and fallback features work
6. **Bright Data**: Research tools show "configure API" message

**Your API setup is complete and ready for production!** 🚀
