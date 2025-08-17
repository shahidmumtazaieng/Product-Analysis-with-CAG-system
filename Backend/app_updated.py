"""
Updated FastAPI Application with Enhanced API Configuration
Integration with dynamic LLM selection and proper database storage
"""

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
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.chat_models import init_chat_model
from langgraph.prebuilt import create_react_agent
from langgraph_supervisor import create_supervisor
from langchain_core.messages import convert_to_messages, HumanMessage, AIMessage
from firebase_admin import credentials, initialize_app, auth, firestore, storage
import firebase_admin
import base64
from PIL import Image
import io
import re

# Import our new API configuration system
from api_configuration_endpoint import api_config_router, config_manager, APIConfigurationManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Import existing components
from api_key_management import APIKeyManager
from product_analysis_tools import ProductAnalysisTools
from bright_data_integration import BrightDataMCPIntegration
from specialized_agents import AgentOrchestrator
from conversational_rag_system import ConversationalRAGSystem, ConversationContext
from user_management import UserManager

# Initialize Firebase
try:
    if not firebase_admin._apps:
        cred = credentials.Certificate(os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-credentials.json"))
        initialize_app(cred)
    db = firestore.client()
    logger.info("✅ Firebase initialized successfully")
except Exception as e:
    logger.warning(f"⚠️  Firebase initialization failed: {e}")
    logger.info("🔄 Running in development mode without Firebase authentication")
    db = None

# Initialize managers
user_manager = UserManager() if db else None
api_key_manager = APIKeyManager() if db else None

# FastAPI app
app = FastAPI(
    title="Enhanced TikTok Shop Analytics Platform",
    description="AI-powered e-commerce analytics with dynamic LLM selection and secure API key management",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API configuration router
app.include_router(api_config_router)

# OAuth2 for token-based authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Enhanced Pydantic models
class User(BaseModel):
    email: str = Field(..., description="User email address")
    llm_provider: str = Field(..., description="Selected LLM provider")
    llm_api_key: str = Field(..., description="LLM API key")
    bright_data_api_key: str = Field(..., description="Bright Data API key")

class ChatRequest(BaseModel):
    tool: str = Field(..., description="Tool identifier")
    message: str = Field(..., description="User message")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    use_user_keys: bool = Field(True, description="Use user's API keys instead of system keys")

class EnhancedResearchRequest(BaseModel):
    tool: str = Field(..., description="Tool identifier")
    platform: str = Field(..., description="E-commerce platform")
    query: str = Field(..., description="Search query")
    analysis_types: List[str] = Field(..., description="Types of analysis to perform")
    filters: Optional[Dict[str, Any]] = Field(None, description="Research filters")
    use_user_keys: bool = Field(True, description="Use user's API keys")

class ImageVerification(BaseModel):
    youtube_url: str = Field(..., description="YouTube channel URL")
    screenshot_data: str = Field(..., description="Base64 encoded screenshot")

# Enhanced dependency to verify user and get API configuration
async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    try:
        decoded = auth.verify_id_token(token)
        user_id = decoded["uid"]

        # Create or update user profile
        if user_manager:
            user_profile = await user_manager.create_user_profile(decoded)
            access_check = await user_manager.check_user_access(user_id)
        else:
            # Development mode
            user_profile = None
            access_check = {"has_access": True, "reason": "development_mode"}

        # Get user's API configuration
        user_config = await config_manager.get_user_configuration(user_id)

        user_data = {
            "uid": user_id,
            "email": decoded["email"],
            "profile": user_profile.__dict__ if user_profile else {},
            "access": access_check,
            "api_config": user_config
        }

        return user_data

    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        # For development, return a test user
        if os.getenv("APP_ENV") == "development":
            return {
                "uid": "dev_user",
                "email": "dev@test.com",
                "profile": {},
                "access": {"has_access": True},
                "api_config": {"is_configured": False}
            }
        raise HTTPException(status_code=401, detail="Authentication failed")

# Enhanced dependency for endpoints requiring API configuration
async def get_configured_user(user_data: Dict = Depends(get_current_user)) -> Dict[str, Any]:
    """Dependency that requires user to have API keys configured"""
    
    api_config = user_data.get("api_config", {})
    
    if not api_config.get("is_configured"):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "API configuration required",
                "message": "Please configure your LLM and Bright Data API keys",
                "action": "configure_apis",
                "redirect": "/api-configuration"
            }
        )
    
    return user_data

# Enhanced function to get user's LLM client
async def get_user_llm_client(user_id: str, provider: str = None) -> Any:
    """Get LLM client using user's API keys"""
    
    # Get user's decrypted keys
    user_keys = await config_manager.get_decrypted_keys(user_id)
    
    if not user_keys:
        raise HTTPException(
            status_code=403,
            detail="No API configuration found. Please configure your API keys."
        )
    
    llm_provider = provider or user_keys.get("llm_provider", "anthropic")
    llm_api_key = user_keys.get("llm_api_key")
    
    if not llm_api_key:
        raise HTTPException(
            status_code=403,
            detail=f"No {llm_provider} API key configured"
        )
    
    # Initialize LLM client based on provider
    if llm_provider == "anthropic":
        import anthropic
        return anthropic.Anthropic(api_key=llm_api_key)
    elif llm_provider == "openai":
        import openai
        return openai.OpenAI(api_key=llm_api_key)
    elif llm_provider == "gemini":
        import google.generativeai as genai
        genai.configure(api_key=llm_api_key)
        return genai.GenerativeModel('gemini-1.5-flash')
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported LLM provider: {llm_provider}"
        )

# Enhanced function to get user's Bright Data client
async def get_user_bright_data_client(user_id: str) -> MultiServerMCPClient:
    """Get Bright Data MCP client using user's API key"""
    
    user_keys = await config_manager.get_decrypted_keys(user_id)
    bright_data_key = user_keys.get("bright_data_api_key")
    
    if not bright_data_key:
        raise HTTPException(
            status_code=403,
            detail="No Bright Data API key configured"
        )
    
    return MultiServerMCPClient({
        "bright_data": {
            "command": "npx",
            "args": ["@brightdata/mcp"],
            "env": {
                "API_TOKEN": bright_data_key,
                "WEB_UNLOCKER_ZONE": os.getenv("WEB_UNLOCKER_ZONE", "unblocker"),
                "BROWSER_ZONE": os.getenv("BROWSER_ZONE", "scraping_browser")
            },
            "transport": "stdio",
        }
    })

# Enhanced chat endpoint with dynamic LLM selection
@app.post("/chat")
async def enhanced_chat(
    request: ChatRequest,
    user_data: Dict[str, Any] = Depends(get_configured_user)
):
    """Enhanced chat endpoint with user's API keys"""
    
    try:
        user_id = user_data["uid"]
        
        # Get user's LLM client
        llm_client = await get_user_llm_client(user_id)
        
        # Get user's API configuration
        user_config = await config_manager.get_decrypted_keys(user_id)
        llm_provider = user_config.get("llm_provider", "anthropic")
        
        # Process the chat request based on LLM provider
        if llm_provider == "anthropic":
            response = llm_client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1000,
                messages=[{"role": "user", "content": request.message}]
            )
            content = response.content[0].text
            
        elif llm_provider == "openai":
            response = llm_client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[{"role": "user", "content": request.message}],
                max_tokens=1000
            )
            content = response.choices[0].message.content
            
        elif llm_provider == "gemini":
            response = llm_client.generate_content(request.message)
            content = response.text
            
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported provider: {llm_provider}")
        
        return {
            "success": True,
            "response": content,
            "provider_used": llm_provider,
            "tool": request.tool,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Enhanced chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Enhanced research endpoint
@app.post("/research")
async def enhanced_research(
    request: EnhancedResearchRequest,
    user_data: Dict[str, Any] = Depends(get_configured_user)
):
    """Enhanced research endpoint using user's API keys"""
    
    try:
        user_id = user_data["uid"]
        
        # Get user's Bright Data client
        bright_data_client = await get_user_bright_data_client(user_id)
        
        # Get user's LLM client  
        llm_client = await get_user_llm_client(user_id)
        
        # Perform research using user's API keys
        # This would integrate with your existing research logic
        # but using the user's configured API keys
        
        return {
            "success": True,
            "message": "Research completed using your configured API keys",
            "platform": request.platform,
            "query": request.query,
            "analysis_types": request.analysis_types,
            "timestamp": datetime.now().isoformat(),
            "results": {
                "note": "This would contain the actual research results using your API keys"
            }
        }
        
    except Exception as e:
        logger.error(f"Enhanced research error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# API Configuration status endpoint
@app.get("/api-config-status")
async def get_api_config_status(user_data: Dict[str, Any] = Depends(get_current_user)):
    """Get user's API configuration status for frontend"""
    
    user_id = user_data["uid"]
    config_data = await config_manager.get_user_configuration(user_id)
    
    return {
        "success": True,
        "user_id": user_id,
        "is_configured": config_data.get("is_configured", False),
        "llm_provider": config_data.get("llm_provider"),
        "masked_llm_key": config_data.get("masked_llm_key"),
        "masked_bright_data_key": config_data.get("masked_bright_data_key"),
        "configuration_date": config_data.get("configured_at"),
        "can_use_tools": config_data.get("is_configured", False),
        "demo_available": True
    }

# Demo mode endpoint for users without API keys
@app.post("/demo/chat")
async def demo_chat(
    request: ChatRequest,
    user_data: Dict[str, Any] = Depends(get_current_user)
):
    """Demo chat using system API keys with limitations"""
    
    try:
        # Use system API keys for demo
        system_provider = os.getenv("LLM_PROVIDER", "gemini")  # Use Gemini for demo
        
        if system_provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            # Add demo limitation message
            demo_message = f"[DEMO MODE] {request.message}\n\nNote: You're using demo mode with limited features. Configure your API keys for full access."
            
            response = model.generate_content(demo_message)
            content = response.text
            
        else:
            content = "Demo mode is available. Please configure your API keys for full functionality."
        
        return {
            "success": True,
            "response": content,
            "mode": "demo",
            "provider_used": system_provider,
            "limitations": [
                "Limited daily usage",
                "Basic analysis only", 
                "No custom configurations"
            ],
            "upgrade_message": "Configure your API keys to unlock full features",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Demo chat error: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Demo service temporarily unavailable"
        }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "features": {
            "dynamic_llm_selection": True,
            "secure_key_storage": True,
            "demo_mode": True,
            "database_integration": True
        }
    }

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Enhanced TikTok Shop Analytics Platform",
        "version": "2.0.0",
        "features": [
            "Dynamic LLM Provider Selection",
            "Secure API Key Management", 
            "Multi-Database Storage",
            "Demo Mode Available",
            "Real-time Analytics"
        ],
        "endpoints": {
            "api_configuration": "/api/config/*",
            "chat": "/chat",
            "research": "/research", 
            "demo": "/demo/*",
            "docs": "/docs"
        },
        "documentation": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
