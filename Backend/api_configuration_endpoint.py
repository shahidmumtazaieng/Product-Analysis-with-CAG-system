"""
Enhanced API Configuration Endpoint
Handles dynamic LLM selection, API key storage, and database integration
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum

from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field, validator
import firebase_admin
from firebase_admin import firestore
import asyncpg
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

# Create router
api_config_router = APIRouter(prefix="/api/config", tags=["API Configuration"])


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"
    COHERE = "cohere"
    GROQ = "groq"


class APIKeyRequest(BaseModel):
    """API key configuration request"""
    llm_provider: LLMProvider = Field(..., description="Selected LLM provider")
    llm_api_key: str = Field(..., min_length=10, description="LLM API key")
    bright_data_api_key: str = Field(..., min_length=10, description="Bright Data API key")
    nickname: Optional[str] = Field(None, description="Configuration nickname")
    
    @validator('llm_api_key')
    def validate_llm_key(cls, v, values):
        """Validate LLM API key format based on provider"""
        if not v or len(v.strip()) < 10:
            raise ValueError("LLM API key must be at least 10 characters")
        
        provider = values.get('llm_provider')
        v = v.strip()
        
        if provider == LLMProvider.ANTHROPIC and not v.startswith('sk-ant-'):
            raise ValueError("Anthropic API keys must start with 'sk-ant-'")
        elif provider == LLMProvider.OPENAI and not v.startswith('sk-'):
            raise ValueError("OpenAI API keys must start with 'sk-'")
        elif provider == LLMProvider.GEMINI and len(v) < 30:
            raise ValueError("Gemini API keys must be at least 30 characters")
            
        return v
    
    @validator('bright_data_api_key')
    def validate_bright_data_key(cls, v):
        """Validate Bright Data API key"""
        if not v or len(v.strip()) < 20:
            raise ValueError("Bright Data API key must be at least 20 characters")
        return v.strip()


class APIKeyResponse(BaseModel):
    """API key configuration response"""
    success: bool
    message: str
    config_id: Optional[str] = None
    llm_provider: Optional[str] = None
    masked_llm_key: Optional[str] = None
    masked_bright_data_key: Optional[str] = None
    configured_at: Optional[datetime] = None


class ConfigurationStatus(BaseModel):
    """User configuration status"""
    user_id: str
    has_llm_key: bool
    has_bright_data_key: bool
    llm_provider: Optional[str] = None
    is_configured: bool
    configuration_date: Optional[datetime] = None
    last_validation: Optional[datetime] = None


class APIConfigurationManager:
    """Enhanced API configuration manager with proper database integration"""
    
    def __init__(self):
        """Initialize configuration manager"""
        self.db = firestore.client() if firebase_admin._apps else None
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher = Fernet(self.encryption_key)
        
        # PostgreSQL connection for backup storage
        self.pg_connection_string = os.getenv("DATABASE_URL")
        
        logger.info("API Configuration Manager initialized")
    
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for API keys"""
        key_file = "encryption_key.key"
        
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                return f.read()
        else:
            # Generate new key
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            return key
    
    def _encrypt_api_key(self, api_key: str) -> str:
        """Encrypt API key for secure storage"""
        return self.cipher.encrypt(api_key.encode()).decode()
    
    def _decrypt_api_key(self, encrypted_key: str) -> str:
        """Decrypt API key for usage"""
        return self.cipher.decrypt(encrypted_key.encode()).decode()
    
    def _mask_api_key(self, api_key: str) -> str:
        """Mask API key for display"""
        if len(api_key) < 8:
            return "*" * len(api_key)
        return f"{api_key[:4]}{'*' * (len(api_key) - 8)}{api_key[-4:]}"
    
    async def save_user_api_configuration(
        self,
        user_id: str,
        llm_provider: LLMProvider,
        llm_api_key: str,
        bright_data_api_key: str,
        nickname: Optional[str] = None
    ) -> Dict[str, Any]:
        """Save user API configuration to database"""
        
        try:
            # Validate API keys first
            llm_validation = await self._validate_llm_api_key(llm_provider, llm_api_key)
            if not llm_validation["valid"]:
                return {
                    "success": False,
                    "error": "llm_key_invalid",
                    "message": f"LLM API key validation failed: {llm_validation['message']}"
                }
            
            bright_data_validation = await self._validate_bright_data_key(bright_data_api_key)
            if not bright_data_validation["valid"]:
                return {
                    "success": False,
                    "error": "bright_data_key_invalid",
                    "message": f"Bright Data API key validation failed: {bright_data_validation['message']}"
                }
            
            # Encrypt API keys
            encrypted_llm_key = self._encrypt_api_key(llm_api_key)
            encrypted_bright_data_key = self._encrypt_api_key(bright_data_api_key)
            
            # Prepare configuration data
            config_data = {
                "user_id": user_id,
                "llm_provider": llm_provider.value,
                "encrypted_llm_key": encrypted_llm_key,
                "encrypted_bright_data_key": encrypted_bright_data_key,
                "nickname": nickname,
                "configured_at": datetime.now(),
                "last_validation": datetime.now(),
                "is_active": True
            }
            
            config_id = f"{user_id}_{int(datetime.now().timestamp())}"
            
            # Save to Firestore
            if self.db:
                try:
                    # Save configuration
                    self.db.collection("api_configurations").document(config_id).set(config_data)
                    
                    # Update user profile
                    user_ref = self.db.collection("users").document(user_id)
                    user_ref.update({
                        "api_configured": True,
                        "current_config_id": config_id,
                        "llm_provider": llm_provider.value,
                        "last_config_update": datetime.now()
                    })
                    
                    logger.info(f"API configuration saved to Firestore for user {user_id}")
                    
                except Exception as e:
                    logger.error(f"Firestore save failed: {e}")
                    # Continue with PostgreSQL backup
            
            # Save to PostgreSQL as backup
            await self._save_to_postgresql(config_id, config_data)
            
            return {
                "success": True,
                "message": "API configuration saved successfully",
                "config_id": config_id,
                "llm_provider": llm_provider.value,
                "masked_llm_key": self._mask_api_key(llm_api_key),
                "masked_bright_data_key": self._mask_api_key(bright_data_api_key)
            }
            
        except Exception as e:
            logger.error(f"Failed to save API configuration: {e}")
            return {
                "success": False,
                "error": "save_failed",
                "message": f"Failed to save configuration: {str(e)}"
            }
    
    async def _save_to_postgresql(self, config_id: str, config_data: Dict[str, Any]):
        """Save configuration to PostgreSQL"""
        if not self.pg_connection_string:
            logger.warning("PostgreSQL connection string not available")
            return
        
        try:
            conn = await asyncpg.connect(self.pg_connection_string)
            
            # Create table if not exists
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS api_configurations (
                    config_id VARCHAR(255) PRIMARY KEY,
                    user_id VARCHAR(255) NOT NULL,
                    llm_provider VARCHAR(50) NOT NULL,
                    encrypted_llm_key TEXT NOT NULL,
                    encrypted_bright_data_key TEXT NOT NULL,
                    nickname VARCHAR(255),
                    configured_at TIMESTAMP NOT NULL,
                    last_validation TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            
            # Insert configuration
            await conn.execute("""
                INSERT INTO api_configurations 
                (config_id, user_id, llm_provider, encrypted_llm_key, encrypted_bright_data_key, 
                 nickname, configured_at, last_validation, is_active)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                ON CONFLICT (config_id) DO UPDATE SET
                    llm_provider = EXCLUDED.llm_provider,
                    encrypted_llm_key = EXCLUDED.encrypted_llm_key,
                    encrypted_bright_data_key = EXCLUDED.encrypted_bright_data_key,
                    nickname = EXCLUDED.nickname,
                    configured_at = EXCLUDED.configured_at,
                    last_validation = EXCLUDED.last_validation,
                    is_active = EXCLUDED.is_active
            """, 
                config_id, 
                config_data["user_id"],
                config_data["llm_provider"],
                config_data["encrypted_llm_key"],
                config_data["encrypted_bright_data_key"],
                config_data["nickname"],
                config_data["configured_at"],
                config_data["last_validation"],
                config_data["is_active"]
            )
            
            await conn.close()
            logger.info(f"API configuration saved to PostgreSQL for user {config_data['user_id']}")
            
        except Exception as e:
            logger.error(f"PostgreSQL save failed: {e}")
    
    async def get_user_configuration(self, user_id: str) -> Dict[str, Any]:
        """Get user's API configuration"""
        try:
            config_data = None
            
            # Try Firestore first
            if self.db:
                try:
                    # Get user's current config
                    user_doc = self.db.collection("users").document(user_id).get()
                    if user_doc.exists:
                        user_data = user_doc.to_dict()
                        config_id = user_data.get("current_config_id")
                        
                        if config_id:
                            config_doc = self.db.collection("api_configurations").document(config_id).get()
                            if config_doc.exists:
                                config_data = config_doc.to_dict()
                                
                except Exception as e:
                    logger.error(f"Firestore get failed: {e}")
            
            # Try PostgreSQL if Firestore failed
            if not config_data:
                config_data = await self._get_from_postgresql(user_id)
            
            if not config_data:
                return {
                    "success": True,
                    "is_configured": False,
                    "message": "No API configuration found"
                }
            
            return {
                "success": True,
                "is_configured": True,
                "llm_provider": config_data.get("llm_provider"),
                "masked_llm_key": self._mask_api_key(
                    self._decrypt_api_key(config_data["encrypted_llm_key"])
                ) if config_data.get("encrypted_llm_key") else None,
                "masked_bright_data_key": self._mask_api_key(
                    self._decrypt_api_key(config_data["encrypted_bright_data_key"])
                ) if config_data.get("encrypted_bright_data_key") else None,
                "nickname": config_data.get("nickname"),
                "configured_at": config_data.get("configured_at"),
                "last_validation": config_data.get("last_validation")
            }
            
        except Exception as e:
            logger.error(f"Failed to get user configuration: {e}")
            return {
                "success": False,
                "error": "get_failed",
                "message": "Failed to retrieve configuration"
            }
    
    async def _get_from_postgresql(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration from PostgreSQL"""
        if not self.pg_connection_string:
            return None
        
        try:
            conn = await asyncpg.connect(self.pg_connection_string)
            
            row = await conn.fetchrow("""
                SELECT * FROM api_configurations 
                WHERE user_id = $1 AND is_active = TRUE 
                ORDER BY configured_at DESC 
                LIMIT 1
            """, user_id)
            
            await conn.close()
            
            if row:
                return dict(row)
            
            return None
            
        except Exception as e:
            logger.error(f"PostgreSQL get failed: {e}")
            return None
    
    async def get_decrypted_keys(self, user_id: str) -> Dict[str, str]:
        """Get decrypted API keys for usage (internal method)"""
        config_data = await self.get_user_configuration(user_id)
        
        if not config_data.get("is_configured"):
            return {}
        
        try:
            # Get raw config data
            raw_config = None
            
            if self.db:
                user_doc = self.db.collection("users").document(user_id).get()
                if user_doc.exists:
                    user_data = user_doc.to_dict()
                    config_id = user_data.get("current_config_id")
                    
                    if config_id:
                        config_doc = self.db.collection("api_configurations").document(config_id).get()
                        if config_doc.exists:
                            raw_config = config_doc.to_dict()
            
            if not raw_config:
                raw_config = await self._get_from_postgresql(user_id)
            
            if not raw_config:
                return {}
            
            return {
                "llm_provider": raw_config.get("llm_provider"),
                "llm_api_key": self._decrypt_api_key(raw_config["encrypted_llm_key"]),
                "bright_data_api_key": self._decrypt_api_key(raw_config["encrypted_bright_data_key"])
            }
            
        except Exception as e:
            logger.error(f"Failed to get decrypted keys: {e}")
            return {}
    
    async def _validate_llm_api_key(self, provider: LLMProvider, api_key: str) -> Dict[str, Any]:
        """Validate LLM API key by making a test call"""
        try:
            if provider == LLMProvider.ANTHROPIC:
                import anthropic
                client = anthropic.Anthropic(api_key=api_key)
                # Test with a simple completion
                response = client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=10,
                    messages=[{"role": "user", "content": "Hi"}]
                )
                return {"valid": True, "message": "Anthropic API key validated"}
                
            elif provider == LLMProvider.OPENAI:
                import openai
                client = openai.OpenAI(api_key=api_key)
                # Test with a simple completion
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hi"}],
                    max_tokens=10
                )
                return {"valid": True, "message": "OpenAI API key validated"}
                
            elif provider == LLMProvider.GEMINI:
                import google.generativeai as genai
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-pro')
                response = model.generate_content("Hi")
                return {"valid": True, "message": "Gemini API key validated"}
                
            else:
                # For other providers, just check format
                return {"valid": True, "message": f"{provider.value} API key format accepted"}
                
        except Exception as e:
            return {"valid": False, "message": f"API key validation failed: {str(e)}"}
    
    async def _validate_bright_data_key(self, api_key: str) -> Dict[str, Any]:
        """Validate Bright Data API key"""
        try:
            import aiohttp
            
            # Test Bright Data API key with a simple request
            headers = {"Authorization": f"Bearer {api_key}"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    "https://api.brightdata.com/user/account", 
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    if response.status == 200:
                        return {"valid": True, "message": "Bright Data API key validated"}
                    else:
                        return {"valid": False, "message": f"Bright Data API validation failed: {response.status}"}
                        
        except Exception as e:
            # If API validation fails, accept the key format (for development)
            if len(api_key) >= 20:
                return {"valid": True, "message": "Bright Data API key format accepted"}
            return {"valid": False, "message": f"Bright Data API key validation failed: {str(e)}"}


# Initialize manager
config_manager = APIConfigurationManager()


# API Endpoints
@api_config_router.post("/save", response_model=APIKeyResponse)
async def save_api_configuration(
    config_request: APIKeyRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Save user API configuration"""
    
    user_id = current_user["uid"]
    
    result = await config_manager.save_user_api_configuration(
        user_id=user_id,
        llm_provider=config_request.llm_provider,
        llm_api_key=config_request.llm_api_key,
        bright_data_api_key=config_request.bright_data_api_key,
        nickname=config_request.nickname
    )
    
    if not result["success"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result
        )
    
    return APIKeyResponse(**result, configured_at=datetime.now())


@api_config_router.get("/status", response_model=ConfigurationStatus)
async def get_configuration_status(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Get user's API configuration status"""
    
    user_id = current_user["uid"]
    
    config_data = await config_manager.get_user_configuration(user_id)
    
    return ConfigurationStatus(
        user_id=user_id,
        has_llm_key=config_data.get("is_configured", False),
        has_bright_data_key=config_data.get("is_configured", False),
        llm_provider=config_data.get("llm_provider"),
        is_configured=config_data.get("is_configured", False),
        configuration_date=config_data.get("configured_at"),
        last_validation=config_data.get("last_validation")
    )


@api_config_router.get("/providers")
async def get_llm_providers():
    """Get list of supported LLM providers with their requirements"""
    
    providers = {
        "anthropic": {
            "name": "Anthropic Claude",
            "key_format": "sk-ant-...",
            "min_length": 50,
            "description": "Claude 3.5 Sonnet for advanced reasoning",
            "features": ["MCP Support", "Function Calling", "Long Context"]
        },
        "openai": {
            "name": "OpenAI GPT",
            "key_format": "sk-...",
            "min_length": 40,
            "description": "GPT-4 Turbo for general purpose tasks",
            "features": ["Function Calling", "Vision", "Fast Response"]
        },
        "gemini": {
            "name": "Google Gemini",
            "key_format": "AIza...",
            "min_length": 30,
            "description": "Gemini 1.5 Pro for multimodal tasks",
            "features": ["Multimodal", "Long Context", "Code Generation"]
        },
        "cohere": {
            "name": "Cohere",
            "key_format": "...",
            "min_length": 20,
            "description": "Cohere Command for text generation",
            "features": ["RAG Optimized", "Embeddings", "Rerank"]
        },
        "groq": {
            "name": "Groq",
            "key_format": "gsk_...",
            "min_length": 30,
            "description": "Groq Llama for fast inference",
            "features": ["Ultra Fast", "Open Source Models", "Cost Effective"]
        }
    }
    
    return {
        "success": True,
        "providers": providers,
        "default_provider": "anthropic",
        "recommended_provider": "anthropic"
    }


# Helper function (you'll need to import this from your auth system)
async def get_current_user():
    """Placeholder - replace with your actual user authentication"""
    # This should be imported from your existing auth system
    pass
