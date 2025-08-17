import os
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from firebase_admin import firestore
from cryptography.fernet import Fernet
import base64

logger = logging.getLogger(__name__)

class APIKeyManager:
    """Manages user and company API keys with demo session support"""
    
    def __init__(self, db: firestore.Client):
        self.db = db
        self.encryption_key = self._get_or_create_encryption_key()
        self.cipher_suite = Fernet(self.encryption_key)
        
    def _get_or_create_encryption_key(self) -> bytes:
        """Get or create encryption key for API key storage"""
        key_path = os.getenv("ENCRYPTION_KEY_PATH", "encryption_key.key")
        
        try:
            with open(key_path, "rb") as key_file:
                return key_file.read()
        except FileNotFoundError:
            key = Fernet.generate_key()
            with open(key_path, "wb") as key_file:
                key_file.write(key)
            logger.info("Generated new encryption key for API key storage")
            return key
    
    def _encrypt_api_key(self, api_key: str) -> str:
        """Encrypt API key for secure storage"""
        return base64.b64encode(self.cipher_suite.encrypt(api_key.encode())).decode()
    
    def _decrypt_api_key(self, encrypted_key: str) -> str:
        """Decrypt API key for usage"""
        return self.cipher_suite.decrypt(base64.b64decode(encrypted_key.encode())).decode()
    
    async def configure_user_api_keys(self, user_id: str, api_keys: Dict[str, str]) -> Dict[str, Any]:
        """Configure user's personal API keys"""
        try:
            # Encrypt API keys before storage
            encrypted_keys = {}
            for provider, key in api_keys.items():
                if key and key.strip():
                    encrypted_keys[provider] = self._encrypt_api_key(key)
            
            # Store in Firestore
            user_ref = self.db.collection("users").document(user_id)
            await user_ref.update({
                "api_keys": encrypted_keys,
                "api_keys_configured": True,
                "api_keys_updated_at": firestore.SERVER_TIMESTAMP
            })
            
            logger.info(f"API keys configured for user {user_id}")
            return {
                "success": True,
                "message": "API keys configured successfully",
                "configured_providers": list(encrypted_keys.keys())
            }
            
        except Exception as e:
            logger.error(f"Error configuring API keys for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_user_api_keys(self, user_id: str) -> Dict[str, str]:
        """Get and decrypt user's API keys"""
        try:
            user_doc = await self.db.collection("users").document(user_id).get()
            
            if not user_doc.exists:
                return {}
            
            user_data = user_doc.to_dict()
            encrypted_keys = user_data.get("api_keys", {})
            
            # Decrypt API keys
            decrypted_keys = {}
            for provider, encrypted_key in encrypted_keys.items():
                try:
                    decrypted_keys[provider] = self._decrypt_api_key(encrypted_key)
                except Exception as e:
                    logger.error(f"Error decrypting {provider} API key for user {user_id}: {str(e)}")
                    continue
            
            return decrypted_keys
            
        except Exception as e:
            logger.error(f"Error retrieving API keys for user {user_id}: {str(e)}")
            return {}
    
    async def get_company_api_keys(self) -> Dict[str, str]:
        """Get company default API keys"""
        return {
            "bright_data": os.getenv("COMPANY_BRIGHT_DATA_API_KEY", ""),
            "openai": os.getenv("COMPANY_OPENAI_API_KEY", ""),
            "gemini": os.getenv("COMPANY_GEMINI_API_KEY", ""),
        }
    
    async def get_effective_api_keys(self, user_id: str, use_company_keys: bool = False) -> Dict[str, str]:
        """Get effective API keys based on user preference"""
        if use_company_keys:
            return await self.get_company_api_keys()
        
        user_keys = await self.get_user_api_keys(user_id)
        company_keys = await self.get_company_api_keys()
        
        # Use user keys where available, fallback to company keys
        effective_keys = company_keys.copy()
        effective_keys.update(user_keys)
        
        return effective_keys
    
    async def create_demo_session(self, user_id: str) -> Dict[str, Any]:
        """Create a demo session with limited tokens"""
        try:
            demo_config = {
                "max_requests": 10,  # Maximum requests in demo
                "max_tokens": 50000,  # Maximum tokens in demo
                "expires_at": datetime.now() + timedelta(hours=24),  # 24-hour expiry
                "created_at": datetime.now(),
                "requests_used": 0,
                "tokens_used": 0,
                "is_active": True
            }
            
            # Store demo session in Firestore
            demo_ref = self.db.collection("demo_sessions").document(user_id)
            await demo_ref.set(demo_config)
            
            logger.info(f"Demo session created for user {user_id}")
            return {
                "success": True,
                "demo_session": {
                    "max_requests": demo_config["max_requests"],
                    "max_tokens": demo_config["max_tokens"],
                    "expires_at": demo_config["expires_at"].isoformat(),
                    "requests_remaining": demo_config["max_requests"],
                    "tokens_remaining": demo_config["max_tokens"]
                }
            }
            
        except Exception as e:
            logger.error(f"Error creating demo session for user {user_id}: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def check_demo_session(self, user_id: str) -> Dict[str, Any]:
        """Check demo session status and limits"""
        try:
            demo_doc = await self.db.collection("demo_sessions").document(user_id).get()
            
            if not demo_doc.exists:
                return {
                    "has_demo": False,
                    "can_create_demo": True
                }
            
            demo_data = demo_doc.to_dict()
            
            # Check if demo session is expired
            expires_at = demo_data.get("expires_at")
            if expires_at and expires_at < datetime.now():
                return {
                    "has_demo": False,
                    "expired": True,
                    "can_create_demo": False  # One demo per user
                }
            
            # Calculate remaining limits
            requests_remaining = demo_data.get("max_requests", 0) - demo_data.get("requests_used", 0)
            tokens_remaining = demo_data.get("max_tokens", 0) - demo_data.get("tokens_used", 0)
            
            return {
                "has_demo": True,
                "is_active": demo_data.get("is_active", False),
                "requests_remaining": max(0, requests_remaining),
                "tokens_remaining": max(0, tokens_remaining),
                "expires_at": expires_at.isoformat() if expires_at else None,
                "can_use": requests_remaining > 0 and tokens_remaining > 0
            }
            
        except Exception as e:
            logger.error(f"Error checking demo session for user {user_id}: {str(e)}")
            return {
                "has_demo": False,
                "error": str(e)
            }
    
    async def update_demo_usage(self, user_id: str, tokens_used: int = 0) -> Dict[str, Any]:
        """Update demo session usage"""
        try:
            demo_ref = self.db.collection("demo_sessions").document(user_id)
            demo_doc = await demo_ref.get()
            
            if not demo_doc.exists:
                return {"success": False, "error": "Demo session not found"}
            
            demo_data = demo_doc.to_dict()
            
            # Update usage counters
            new_requests_used = demo_data.get("requests_used", 0) + 1
            new_tokens_used = demo_data.get("tokens_used", 0) + tokens_used
            
            # Check if limits exceeded
            max_requests = demo_data.get("max_requests", 0)
            max_tokens = demo_data.get("max_tokens", 0)
            
            is_active = (new_requests_used < max_requests and 
                        new_tokens_used < max_tokens and
                        demo_data.get("expires_at", datetime.now()) > datetime.now())
            
            await demo_ref.update({
                "requests_used": new_requests_used,
                "tokens_used": new_tokens_used,
                "is_active": is_active,
                "last_used_at": firestore.SERVER_TIMESTAMP
            })
            
            return {
                "success": True,
                "requests_remaining": max(0, max_requests - new_requests_used),
                "tokens_remaining": max(0, max_tokens - new_tokens_used),
                "is_active": is_active
            }
            
        except Exception as e:
            logger.error(f"Error updating demo usage for user {user_id}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    async def get_user_plan_info(self, user_id: str) -> Dict[str, Any]:
        """Get user's plan and API key configuration status"""
        try:
            user_doc = await self.db.collection("users").document(user_id).get()
            
            if not user_doc.exists:
                return {
                    "plan": "free",
                    "api_keys_configured": False,
                    "can_use_company_keys": True,
                    "demo_available": True
                }
            
            user_data = user_doc.to_dict()
            demo_info = await self.check_demo_session(user_id)
            
            return {
                "plan": user_data.get("plan", "free"),
                "api_keys_configured": user_data.get("api_keys_configured", False),
                "can_use_company_keys": True,  # Always allow company keys
                "demo_info": demo_info
            }
            
        except Exception as e:
            logger.error(f"Error getting plan info for user {user_id}: {str(e)}")
            return {
                "plan": "free",
                "api_keys_configured": False,
                "can_use_company_keys": True,
                "demo_available": False,
                "error": str(e)
            }
