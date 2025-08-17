"""
Main Enhanced Backend Integration
FastAPI application with all enhanced modules for frontend integration
"""

import os
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import enhanced modules
from enhanced_product_analysis_api import EnhancedProductAnalysisAPI, AnalysisRequest, AnalysisResult
from enhanced_tiktok_chatbot_api import EnhancedTikTokChatbotAPI, MessageType, ChatMessage, ChatResponse
from enhanced_api_key_management import EnhancedAPIKeyManagement, APIKeyProvider, APIKeyConfig
from api_key_management import APIKeyManager
from user_management import UserManager
from youtube_verification_service import YouTubeVerificationService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Enhanced E-commerce Analytics Backend",
    description="AI-powered e-commerce analytics with TikTok Shop learning",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-frontend-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize core managers
api_key_manager = APIKeyManager()
user_manager = UserManager()
youtube_service = YouTubeVerificationService()

# Initialize enhanced APIs
product_analysis_api = EnhancedProductAnalysisAPI(api_key_manager)
tiktok_chatbot_api = EnhancedTikTokChatbotAPI(api_key_manager)
enhanced_api_key_mgmt = EnhancedAPIKeyManagement(api_key_manager, user_manager)

# Pydantic models for API endpoints
class UserAuthRequest(BaseModel):
    firebase_token: str

class AnalysisExecuteRequest(BaseModel):
    tool: str
    platform: str
    country: str
    use_company_keys: bool = True
    is_demo: bool = False
    parameters: Optional[Dict[str, Any]] = None

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    images: Optional[List[str]] = None
    message_type: str = "text"

class APIKeyAddRequest(BaseModel):
    provider: str
    api_key: str
    nickname: Optional[str] = None
    quota_limit: Optional[float] = None

class AnalysisConversationRequest(BaseModel):
    analysis_id: str
    message: str
    use_company_keys: bool = True

# Helper function to extract user_id from token
async def get_current_user(firebase_token: str = None) -> str:
    """Extract user ID from Firebase token"""
    if not firebase_token:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # In production, validate Firebase token
    # For development, extract user_id from token or use test user
    try:
        if firebase_token == "test_token":
            return "test_user_123"
        
        # TODO: Implement proper Firebase token validation
        user_id = f"user_{firebase_token[-10:]}"  # Temporary implementation
        return user_id
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

# === PRODUCT ANALYSIS ENDPOINTS ===

@app.get("/api/analysis/tools")
async def get_available_tools():
    """Get available analysis tools"""
    try:
        result = await product_analysis_api.get_available_tools()
        return result
    except Exception as e:
        logger.error(f"Failed to get tools: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis tools")

@app.get("/api/analysis/platforms")
async def get_platform_countries():
    """Get platform-country matrix"""
    try:
        result = await product_analysis_api.get_platform_countries()
        return result
    except Exception as e:
        logger.error(f"Failed to get platforms: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve platforms")

@app.post("/api/analysis/validate")
async def validate_analysis_request(
    tool: str = Form(...),
    platform: str = Form(...),
    country: str = Form(...)
):
    """Validate analysis request parameters"""
    try:
        result = await product_analysis_api.validate_analysis_request(tool, platform, country)
        return result
    except Exception as e:
        logger.error(f"Validation failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Validation failed")

@app.post("/api/analysis/execute")
async def execute_analysis(
    request: AnalysisExecuteRequest,
    firebase_token: str = Form(...)
):
    """Execute product analysis"""
    try:
        user_id = await get_current_user(firebase_token)
        
        result = await product_analysis_api.execute_analysis(
            user_id=user_id,
            tool=request.tool,
            platform=request.platform,
            country=request.country,
            params=request.parameters,
            use_company_keys=request.use_company_keys,
            is_demo=request.is_demo
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Analysis execution failed")

# === TIKTOK CHATBOT ENDPOINTS ===

@app.post("/api/chat/tiktok/initialize")
async def initialize_tiktok_chat(
    firebase_token: str = Form(...),
    session_id: Optional[str] = Form(None)
):
    """Initialize TikTok chat session"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await tiktok_chatbot_api.initialize_chat_session(user_id, session_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat initialization failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to initialize chat")

@app.post("/api/chat/tiktok/message")
async def send_tiktok_message(
    request: ChatRequest,
    firebase_token: str = Form(...)
):
    """Send message to TikTok chatbot"""
    try:
        user_id = await get_current_user(firebase_token)
        
        # Convert string message_type to enum
        try:
            message_type = MessageType(request.message_type)
        except ValueError:
            message_type = MessageType.TEXT
        
        result = await tiktok_chatbot_api.process_chat_message(
            user_id=user_id,
            session_id=request.session_id or f"default_{user_id}",
            message=request.message,
            images=request.images,
            message_type=message_type
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat message processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process message")

@app.get("/api/chat/tiktok/history/{session_id}")
async def get_chat_history(
    session_id: str,
    firebase_token: str,
    limit: int = 50
):
    """Get chat history for session"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await tiktok_chatbot_api.get_chat_history(user_id, session_id, limit)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get chat history: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve chat history")

@app.delete("/api/chat/tiktok/clear/{session_id}")
async def clear_chat_session(
    session_id: str,
    firebase_token: str
):
    """Clear chat session"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await tiktok_chatbot_api.clear_chat_session(user_id, session_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to clear chat session: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear chat session")

@app.get("/api/chat/tiktok/sessions")
async def get_user_chat_sessions(firebase_token: str):
    """Get all chat sessions for user"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await tiktok_chatbot_api.get_user_sessions(user_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user sessions: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve sessions")

# === API KEY MANAGEMENT ENDPOINTS ===

@app.get("/api/user/api-keys")
async def get_user_api_keys(firebase_token: str):
    """Get user's API keys"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await enhanced_api_key_mgmt.get_user_api_keys(user_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get API keys: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve API keys")

@app.post("/api/user/api-keys")
async def add_api_key(
    request: APIKeyAddRequest,
    firebase_token: str = Form(...)
):
    """Add API key for user"""
    try:
        user_id = await get_current_user(firebase_token)
        provider = APIKeyProvider(request.provider)
        
        result = await enhanced_api_key_mgmt.add_api_key(
            user_id=user_id,
            provider=provider,
            api_key=request.api_key,
            nickname=request.nickname,
            quota_limit=request.quota_limit
        )
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {str(e)}")
    except Exception as e:
        logger.error(f"Failed to add API key: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to add API key")

@app.put("/api/user/api-keys/{provider}")
async def update_api_key(
    provider: str,
    firebase_token: str,
    api_key: Optional[str] = Form(None),
    nickname: Optional[str] = Form(None),
    quota_limit: Optional[float] = Form(None)
):
    """Update API key for user"""
    try:
        user_id = await get_current_user(firebase_token)
        provider_enum = APIKeyProvider(provider)
        
        result = await enhanced_api_key_mgmt.update_api_key(
            user_id=user_id,
            provider=provider_enum,
            api_key=api_key,
            nickname=nickname,
            quota_limit=quota_limit
        )
        
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {str(e)}")
    except Exception as e:
        logger.error(f"Failed to update API key: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update API key")

@app.delete("/api/user/api-keys/{provider}")
async def delete_api_key(
    provider: str,
    firebase_token: str
):
    """Delete API key for user"""
    try:
        user_id = await get_current_user(firebase_token)
        provider_enum = APIKeyProvider(provider)
        
        result = await enhanced_api_key_mgmt.delete_api_key(user_id, provider_enum)
        return result
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid provider: {str(e)}")
    except Exception as e:
        logger.error(f"Failed to delete API key: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete API key")

@app.post("/api/user/api-keys/validate")
async def validate_user_api_keys(firebase_token: str = Form(...)):
    """Validate all user API keys"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await enhanced_api_key_mgmt.validate_api_keys(user_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate API keys: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to validate API keys")

@app.get("/api/user/demo-mode")
async def get_demo_mode_config(firebase_token: str):
    """Get demo mode configuration"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await enhanced_api_key_mgmt.get_demo_mode_config(user_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get demo config: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get demo configuration")

# === USER MANAGEMENT ENDPOINTS ===

@app.get("/api/user/profile")
async def get_user_profile(firebase_token: str):
    """Get user profile"""
    try:
        user_id = await get_current_user(firebase_token)
        profile = await user_manager.get_user_profile(user_id)
        
        if not profile:
            # Create new user profile
            profile = await user_manager.create_user_profile(user_id, {
                "created_at": datetime.now().isoformat(),
                "subscription_verified": False,
                "api_keys_configured": False
            })
        
        return {
            "success": True,
            "profile": profile
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get user profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve user profile")

# === ANALYSIS CONVERSATION ENDPOINTS (CAG System) ===

@app.post("/api/analysis/conversation/start")
async def start_analysis_conversation(
    analysis_id: str = Form(...),
    firebase_token: str = Form(...)
):
    """Start conversation about cached analysis results"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await product_analysis_api.cag_system.start_analysis_conversation(user_id, analysis_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start analysis conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start conversation")

@app.post("/api/analysis/conversation/message")
async def send_analysis_conversation_message(
    request: AnalysisConversationRequest,
    firebase_token: str = Form(...)
):
    """Send message in analysis conversation"""
    try:
        user_id = await get_current_user(firebase_token)
        
        # Find active session for this analysis
        sessions = product_analysis_api.cag_system.conversation_sessions
        session_id = None
        for sid, session in sessions.items():
            if session.user_id == user_id and session.analysis_id == request.analysis_id:
                session_id = sid
                break
        
        if not session_id:
            return {
                "success": False,
                "error": "session_not_found",
                "message": "No active conversation session found. Please start a conversation first."
            }
        
        result = await product_analysis_api.cag_system.process_conversation_message(
            user_id=user_id,
            session_id=session_id,
            message=request.message,
            use_company_keys=request.use_company_keys
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to process conversation message: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to process message")

@app.get("/api/analysis/conversation/history/{session_id}")
async def get_analysis_conversation_history(
    session_id: str,
    firebase_token: str,
    limit: int = 50
):
    """Get analysis conversation history"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await product_analysis_api.cag_system.get_conversation_history(user_id, session_id, limit)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get conversation history: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve conversation history")

@app.delete("/api/analysis/conversation/clear/{session_id}")
async def clear_analysis_conversation(
    session_id: str,
    firebase_token: str
):
    """Clear analysis conversation history"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await product_analysis_api.cag_system.clear_conversation(user_id, session_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to clear conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to clear conversation")

@app.get("/api/analysis/cached/{analysis_id}/summary")
async def get_cached_analysis_summary(
    analysis_id: str,
    firebase_token: str
):
    """Get summary of cached analysis"""
    try:
        user_id = await get_current_user(firebase_token)
        result = await product_analysis_api.cag_system.get_cached_analysis_summary(user_id, analysis_id)
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get cached analysis summary: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve analysis summary")

@app.post("/api/auth/verify-youtube")
async def verify_youtube_subscription(
    firebase_token: str = Form(...),
    screenshot: UploadFile = File(...)
):
    """Verify YouTube subscription with screenshot"""
    try:
        user_id = await get_current_user(firebase_token)
        
        # Read screenshot data
        screenshot_data = await screenshot.read()
        
        # Process verification
        result = await youtube_service.verify_subscription_screenshot(
            user_id=user_id,
            screenshot_data=screenshot_data,
            filename=screenshot.filename
        )
        
        # Update user profile if verification successful
        if result.get("verified"):
            await user_manager.update_user_profile(user_id, {
                "subscription_verified": True,
                "verification_date": datetime.now().isoformat()
            })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"YouTube verification failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Verification failed")

# === HEALTH CHECK ===

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "services": {
            "product_analysis": "ready",
            "tiktok_chatbot": "ready",
            "api_key_management": "ready",
            "user_management": "ready"
        }
    }

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Enhanced E-commerce Analytics Backend",
        "version": "2.0.0",
        "documentation": "/docs",
        "health": "/health"
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return {
        "success": False,
        "error": "http_error",
        "status_code": exc.status_code,
        "message": exc.detail
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {str(exc)}")
    return {
        "success": False,
        "error": "internal_error",
        "message": "An internal error occurred"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
