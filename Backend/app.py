
import os
import asyncio
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import OAuth2PasswordBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore, auth
import base64
from PIL import Image
import io
import google.generativeai as genai
from anthropic import Anthropic

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Firebase
try:
    if not firebase_admin._apps:
        cred = credentials.Certificate("firebase-credentials.json")
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    logger.info("✅ Firebase initialized successfully")
except Exception as e:
    logger.warning(f"⚠️ Firebase initialization failed: {e}")
    db = None

# Initialize AI providers
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# FastAPI app
app = FastAPI(
    title="TikTok Analytics Pro - Complete System",
    description="YouTube verification + TikTok learning + Product research platform",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# YouTube Channel Configuration
YOUTUBE_CHANNEL_CONFIG = {
    "channel_name": "Bilal Sirbuland",
    "channel_url": "https://www.youtube.com/@bilalsirbuland",
    "channel_id": "UCxxxxxxxxxxxxxxxxxxxxx",  # Replace with actual channel ID
    "required_subscription": True,
    "verification_text": "Subscribed"
}

# User States
class UserState:
    PENDING = "pending"
    VERIFIED = "verified"
    DEMO_MODE = "demo_mode"
    API_CONFIGURED = "api_configured"
    ACTIVE = "active"

# Pydantic models
class UserRegistration(BaseModel):
    email: str
    password: str
    full_name: str

class YouTubeVerification(BaseModel):
    screenshot_base64: str
    channel_url: str

class APIConfiguration(BaseModel):
    demo_mode: bool = True
    anthropic_api_key: Optional[str] = None
    bright_data_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None

class ChatMessage(BaseModel):
    message: str
    service: str  # "tiktok_learning" or "product_research"
    context: Optional[Dict[str, Any]] = None

class ProductResearchRequest(BaseModel):
    tool: str  # "best_sellers", "market_gap", "find_trends"
    platform: str  # "amazon", "tiktok_shop", etc.
    country: str
    query: str
    filters: Optional[Dict[str, Any]] = None

# User Management
class UserManager:
    def __init__(self):
        self.db = db

    async def create_user(self, email: str, uid: str, full_name: str) -> Dict[str, Any]:
        """Create new user in pending state"""
        user_data = {
            "email": email,
            "uid": uid,
            "full_name": full_name,
            "state": UserState.PENDING,
            "created_at": datetime.now(),
            "youtube_verified": False,
            "api_configured": False,
            "demo_tokens_used": 0,
            "demo_tokens_limit": 100
        }
        
        if self.db:
            self.db.collection("users").document(uid).set(user_data)
        
        return user_data

    async def get_user(self, uid: str) -> Optional[Dict[str, Any]]:
        """Get user by UID"""
        if not self.db:
            return None
        
        doc = self.db.collection("users").document(uid).get()
        return doc.to_dict() if doc.exists else None

    async def update_user_state(self, uid: str, new_state: str, additional_data: Dict = None) -> bool:
        """Update user state"""
        if not self.db:
            return False
        
        update_data = {"state": new_state, "updated_at": datetime.now()}
        if additional_data:
            update_data.update(additional_data)
        
        self.db.collection("users").document(uid).update(update_data)
        return True

user_manager = UserManager()

# YouTube Verification AI
class YouTubeVerificationAI:
    def __init__(self):
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    async def verify_screenshot(self, screenshot_base64: str, channel_url: str) -> Dict[str, Any]:
        """Verify YouTube subscription screenshot using Gemini Vision"""
        try:
            # Decode image
            image_data = base64.b64decode(screenshot_base64.split(',')[1] if ',' in screenshot_base64 else screenshot_base64)
            image = Image.open(io.BytesIO(image_data))

            # Prepare verification prompt
            prompt = f"""
            Analyze this YouTube screenshot to verify subscription to the channel: {YOUTUBE_CHANNEL_CONFIG['channel_name']}

            Check for:
            1. Channel name matches: "{YOUTUBE_CHANNEL_CONFIG['channel_name']}"
            2. "Subscribed" button or text is visible
            3. Channel URL matches pattern: {YOUTUBE_CHANNEL_CONFIG['channel_url']}
            4. Screenshot appears authentic (not edited)

            Respond in JSON format:
            {{
                "verified": true/false,
                "confidence": 0.0-1.0,
                "details": {{
                    "channel_name_found": true/false,
                    "subscribed_status": true/false,
                    "url_matches": true/false,
                    "authentic": true/false
                }},
                "reasoning": "explanation of decision"
            }}
            """

            # Send to Gemini
            response = self.model.generate_content([prompt, image])
            
            # Parse response
            try:
                result = json.loads(response.text)
                return result
            except json.JSONDecodeError:
                # Fallback parsing
                return {
                    "verified": "verified" in response.text.lower() and "true" in response.text.lower(),
                    "confidence": 0.7,
                    "details": {"ai_parsing": "fallback"},
                    "reasoning": response.text
                }

        except Exception as e:
            logger.error(f"YouTube verification error: {e}")
            return {
                "verified": False,
                "confidence": 0.0,
                "details": {"error": str(e)},
                "reasoning": "Verification failed due to technical error"
            }

youtube_verifier = YouTubeVerificationAI()

# TikTok Learning Service (FREE - uses owner's Gemini API)
class TikTokLearningService:
    def __init__(self):
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        self.knowledge_base = self._load_knowledge_base()

    def _load_knowledge_base(self) -> str:
        """Load TikTok Shop knowledge from various sources"""
        return """
        TikTok Shop Knowledge Base:
        
        1. PRODUCT HUNTING:
        - Research trending products using TikTok's Creative Center
        - Analyze competitor stores and bestsellers
        - Use keyword research tools for product discovery
        - Check product validation metrics (engagement, views, sales)
        
        2. COMPLIANCE & POLICIES:
        - Follow TikTok Shop seller policies strictly
        - Ensure product listings meet quality standards
        - Avoid restricted categories and banned products
        - Maintain seller performance metrics
        
        3. ACCOUNT REINSTATEMENT:
        - Submit proper appeals with documentation
        - Address policy violations specifically
        - Provide proof of corrective actions
        - Follow up systematically with support
        
        4. MARKETING STRATEGIES:
        - Create engaging video content showcasing products
        - Use trending sounds and hashtags
        - Collaborate with micro-influencers
        - Optimize posting times for target audience
        
        5. GROWTH TACTICS:
        - Focus on organic reach through quality content
        - Engage authentically with community
        - Cross-promote on other social platforms
        - Analyze performance metrics and adjust strategy
        """

    async def chat(self, message: str, user_id: str) -> Dict[str, Any]:
        """Handle TikTok learning chat - FREE service"""
        try:
            # Increment usage (for monitoring, not limiting)
            if db:
                db.collection("usage").document(f"tiktok_learning_{user_id}").set({
                    "last_used": datetime.now(),
                    "message_count": firestore.Increment(1)
                }, merge=True)

            # Generate response using owner's Gemini API
            prompt = f"""
            You are an expert TikTok Shop consultant with deep knowledge of e-commerce, social media marketing, and TikTok platform specifics.

            Knowledge Base Context:
            {self.knowledge_base}

            User Question: {message}

            Provide a comprehensive, actionable response that includes:
            1. Direct answer to the question
            2. Step-by-step guidance if applicable
            3. Best practices and tips
            4. Potential pitfalls to avoid
            5. Related strategies or tools

            Respond in a friendly, professional tone with practical advice.
            """

            response = self.model.generate_content(prompt)

            return {
                "response": response.text,
                "service": "tiktok_learning",
                "cost_to_user": "FREE",
                "powered_by": "Bilal Sirbuland's Gemini API",
                "sources": ["TikTok Shop Knowledge Base", "Expert Consultation"],
                "confidence": 0.9
            }

        except Exception as e:
            logger.error(f"TikTok learning error: {e}")
            return {
                "response": "I apologize, but I'm having trouble processing your request. Please try again.",
                "error": str(e),
                "service": "tiktok_learning"
            }

tiktok_service = TikTokLearningService()

# Product Research Service (PAID - uses user's APIs)
class ProductResearchService:
    def __init__(self):
        self.supported_platforms = ["amazon", "ebay", "walmart", "tiktok_shop", "aliexpress"]
        self.supported_tools = ["best_sellers", "market_gap", "find_trends", "price_analysis"]

    async def research(self, request: ProductResearchRequest, user_apis: Dict[str, str]) -> Dict[str, Any]:
        """Perform product research using user's APIs"""
        try:
            # Validate user has required APIs
            if not user_apis.get("anthropic_api_key") or not user_apis.get("bright_data_api_key"):
                raise HTTPException(
                    status_code=402,
                    detail={
                        "error": "API keys required",
                        "message": "Product research requires your Anthropic and Bright Data API keys",
                        "required_apis": ["anthropic_api_key", "bright_data_api_key"]
                    }
                )

            # Simulate research process (replace with actual Bright Data + Anthropic integration)
            research_data = await self._simulate_research(request, user_apis)

            return {
                "success": True,
                "data": research_data,
                "tool": request.tool,
                "platform": request.platform,
                "country": request.country,
                "cost_to_user": "Your API usage",
                "apis_used": ["anthropic", "bright_data"]
            }

        except Exception as e:
            logger.error(f"Product research error: {e}")
            raise HTTPException(status_code=500, detail=f"Research failed: {str(e)}")

    async def _simulate_research(self, request: ProductResearchRequest, user_apis: Dict[str, str]) -> Dict[str, Any]:
        """Simulate research results (replace with actual implementation)"""
        return {
            "products": [
                {
                    "name": f"Sample Product for {request.platform}",
                    "price": "$29.99",
                    "sales": 1250,
                    "competition": "Low",
                    "opportunity_score": 8.5,
                    "category": "Electronics"
                }
            ],
            "summary": {
                "total_products": 50,
                "high_opportunity": 12,
                "avg_price": "$34.50",
                "top_category": "Home & Garden"
            },
            "recommendations": [
                "Focus on electronics category",
                "Price range $25-40 shows best margins",
                "Low competition in home automation niche"
            ]
        }

product_research = ProductResearchService()

# Dependencies
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    """Get current user from token"""
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    try:
        decoded = auth.verify_id_token(token)
        user_data = await user_manager.get_user(decoded["uid"])
        
        if not user_data:
            raise HTTPException(status_code=404, detail="User not found")
        
        return user_data
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")

async def require_verified_user(user: Dict = Depends(get_current_user)) -> Dict[str, Any]:
    """Require user to be YouTube verified"""
    if user["state"] == UserState.PENDING:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "verification_required",
                "message": "Please complete YouTube channel verification",
                "next_step": "youtube_verification"
            }
        )
    return user

async def require_active_user(user: Dict = Depends(require_verified_user)) -> Dict[str, Any]:
    """Require user to have API configured or be in demo mode"""
    if user["state"] not in [UserState.DEMO_MODE, UserState.API_CONFIGURED, UserState.ACTIVE]:
        raise HTTPException(
            status_code=403,
            detail={
                "error": "configuration_required",
                "message": "Please choose demo mode or configure your API keys",
                "next_step": "api_configuration"
            }
        )
    return user

# API Endpoints

@app.get("/")
async def root():
    return {
        "message": "TikTok Analytics Pro - Complete System",
        "services": {
            "tiktok_learning": "FREE - Powered by owner's Gemini API",
            "product_research": "PAID - Uses your APIs (Anthropic + Bright Data)"
        },
        "youtube_channel": YOUTUBE_CHANNEL_CONFIG,
        "status": "operational"
    }

# Authentication Endpoints
@app.post("/auth/register")
async def register(user: UserRegistration):
    """Register new user"""
    try:
        # Create Firebase user (in production)
        # For demo, create local user
        uid = f"user_{user.email.split('@')[0]}_{int(datetime.now().timestamp())}"
        
        user_data = await user_manager.create_user(user.email, uid, user.full_name)
        
        return {
            "message": "Registration successful",
            "user": user_data,
            "next_step": "youtube_verification",
            "youtube_channel": YOUTUBE_CHANNEL_CONFIG
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/auth/verify-youtube")
async def verify_youtube(verification: YouTubeVerification, user: Dict = Depends(get_current_user)):
    """Verify YouTube subscription with AI"""
    try:
        # Verify screenshot with AI
        result = await youtube_verifier.verify_screenshot(
            verification.screenshot_base64,
            verification.channel_url
        )
        
        if result["verified"] and result["confidence"] > 0.7:
            # Update user to verified state
            await user_manager.update_user_state(
                user["uid"],
                UserState.VERIFIED,
                {
                    "youtube_verified": True,
                    "verification_details": result,
                    "verified_at": datetime.now()
                }
            )
            
            return {
                "success": True,
                "message": "YouTube subscription verified!",
                "verification_result": result,
                "next_step": "choose_mode"
            }
        else:
            return {
                "success": False,
                "message": "Verification failed. Please ensure you're subscribed and screenshot is clear.",
                "verification_result": result,
                "retry_allowed": True
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")

@app.post("/auth/configure-mode")
async def configure_mode(config: APIConfiguration, user: Dict = Depends(require_verified_user)):
    """Configure user mode (demo or API keys)"""
    try:
        if config.demo_mode:
            # Set user to demo mode
            await user_manager.update_user_state(
                user["uid"],
                UserState.DEMO_MODE,
                {
                    "mode": "demo",
                    "demo_tokens_used": 0,
                    "demo_tokens_limit": 100
                }
            )
            
            return {
                "success": True,
                "mode": "demo",
                "message": "Demo mode activated! You have 100 free research tokens.",
                "services": {
                    "tiktok_learning": "Unlimited FREE access",
                    "product_research": "100 demo tokens using our APIs"
                },
                "redirect": "/dashboard"
            }
        else:
            # Configure API keys
            if not config.anthropic_api_key or not config.bright_data_api_key:
                raise HTTPException(
                    status_code=400,
                    detail="Anthropic and Bright Data API keys are required"
                )
            
            # Store encrypted API keys (implement encryption)
            api_data = {
                "anthropic_api_key": config.anthropic_api_key,
                "bright_data_api_key": config.bright_data_api_key,
                "openai_api_key": config.openai_api_key
            }
            
            await user_manager.update_user_state(
                user["uid"],
                UserState.API_CONFIGURED,
                {
                    "mode": "api_configured",
                    "api_keys": api_data,  # Encrypt in production
                    "api_configured": True
                }
            )
            
            return {
                "success": True,
                "mode": "api_configured",
                "message": "API keys configured successfully!",
                "services": {
                    "tiktok_learning": "Unlimited FREE access",
                    "product_research": "Unlimited using your APIs"
                },
                "redirect": "/dashboard"
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Configuration failed: {str(e)}")

# Service Endpoints

@app.post("/services/tiktok-learning/chat")
async def tiktok_learning_chat(message: ChatMessage, user: Dict = Depends(require_verified_user)):
    """TikTok learning chat - FREE service"""
    try:
        response = await tiktok_service.chat(message.message, user["uid"])
        
        # Log usage
        if db:
            db.collection("chat_history").add({
                "user_id": user["uid"],
                "service": "tiktok_learning",
                "message": message.message,
                "response": response["response"],
                "timestamp": datetime.now(),
                "cost": "FREE"
            })
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")

@app.post("/services/product-research")
async def product_research_endpoint(request: ProductResearchRequest, user: Dict = Depends(require_active_user)):
    """Product research - Uses user's APIs or demo tokens"""
    try:
        if user["state"] == UserState.DEMO_MODE:
            # Check demo tokens
            if user.get("demo_tokens_used", 0) >= user.get("demo_tokens_limit", 100):
                raise HTTPException(
                    status_code=402,
                    detail={
                        "error": "demo_limit_reached",
                        "message": "Demo tokens exhausted. Please configure your API keys.",
                        "action": "configure_apis"
                    }
                )
            
            # Use company APIs for demo
            user_apis = {
                "anthropic_api_key": os.getenv("ANTHROPIC_API_KEY"),
                "bright_data_api_key": os.getenv("BRIGHT_DATA_API_KEY")
            }
            
            # Increment demo token usage
            await user_manager.update_user_state(
                user["uid"],
                UserState.DEMO_MODE,
                {"demo_tokens_used": user.get("demo_tokens_used", 0) + 1}
            )
        
        else:
            # Use user's APIs
            user_apis = user.get("api_keys", {})
        
        result = await product_research.research(request, user_apis)
        
        # Log usage
        if db:
            db.collection("research_history").add({
                "user_id": user["uid"],
                "tool": request.tool,
                "platform": request.platform,
                "country": request.country,
                "query": request.query,
                "result": result,
                "timestamp": datetime.now(),
                "mode": user["state"]
            })
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Research failed: {str(e)}")

# Utility Endpoints

@app.get("/user/status")
async def get_user_status(user: Dict = Depends(get_current_user)):
    """Get user status and available actions"""
    return {
        "user": {
            "email": user["email"],
            "state": user["state"],
            "youtube_verified": user.get("youtube_verified", False),
            "api_configured": user.get("api_configured", False),
            "demo_tokens_remaining": user.get("demo_tokens_limit", 100) - user.get("demo_tokens_used", 0)
        },
        "services": {
            "tiktok_learning": {
                "available": user["state"] != UserState.PENDING,
                "cost": "FREE"
            },
            "product_research": {
                "available": user["state"] in [UserState.DEMO_MODE, UserState.API_CONFIGURED, UserState.ACTIVE],
                "cost": "Demo tokens" if user["state"] == UserState.DEMO_MODE else "Your APIs"
            }
        },
        "youtube_channel": YOUTUBE_CHANNEL_CONFIG
    }

@app.get("/platforms")
async def get_supported_platforms():
    """Get supported platforms and tools"""
    return {
        "platforms": product_research.supported_platforms,
        "tools": product_research.supported_tools,
        "countries": ["US", "UK", "CA", "AU", "DE", "FR", "IT", "ES"]
    }

@app.get("/health")
async def health_check():
    """System health check"""
    return {
        "status": "healthy",
        "services": {
            "firebase": db is not None,
            "gemini": bool(os.getenv("GEMINI_API_KEY")),
            "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
            "bright_data": bool(os.getenv("BRIGHT_DATA_API_KEY"))
        },
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
