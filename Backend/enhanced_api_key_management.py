"""
Enhanced API Key Management
CRUD operations and validation for frontend integration
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator
from fastapi import HTTPException

from api_key_management import APIKeyManager
from user_management import UserManager

logger = logging.getLogger(__name__)

class APIKeyProvider(str, Enum):
    """Supported API key providers"""
    ANTHROPIC = "anthropic"
    BRIGHT_DATA = "bright_data"
    OPENAI = "openai"
    GEMINI = "gemini"

class APIKeyStatus(str, Enum):
    """API key validation status"""
    VALID = "valid"
    INVALID = "invalid"
    EXPIRED = "expired"
    QUOTA_EXCEEDED = "quota_exceeded"
    NOT_CONFIGURED = "not_configured"

class APIKeyConfig(BaseModel):
    """API key configuration model"""
    provider: APIKeyProvider = Field(..., description="API key provider")
    api_key: str = Field(..., description="API key value")
    nickname: Optional[str] = Field(None, description="User-friendly nickname")
    quota_limit: Optional[float] = Field(None, description="Monthly quota limit in USD")
    
    @validator('api_key')
    def validate_api_key(cls, v):
        if not v or len(v.strip()) < 10:
            raise ValueError("API key must be at least 10 characters long")
        return v.strip()

class APIKeyInfo(BaseModel):
    """API key information for frontend display"""
    provider: str
    nickname: Optional[str]
    status: APIKeyStatus
    masked_key: str
    quota_used: Optional[float] = None
    quota_limit: Optional[float] = None
    last_validated: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

class DemoModeConfig(BaseModel):
    """Demo mode configuration"""
    enabled: bool = Field(default=True, description="Demo mode enabled")
    daily_limit: int = Field(default=5, description="Daily analysis limit")
    monthly_limit: int = Field(default=50, description="Monthly analysis limit")
    features_limited: List[str] = Field(default_factory=lambda: ["trend_analysis", "competitor_intelligence"], description="Limited features in demo")

class EnhancedAPIKeyManagement:
    """Enhanced API key management with frontend integration"""
    
    def __init__(self, api_key_manager: APIKeyManager, user_manager: UserManager):
        self.api_key_manager = api_key_manager
        self.user_manager = user_manager
        
        # Provider requirements for different tools
        self.tool_requirements = {
            "product_analysis": ["bright_data", "anthropic"],
            "tiktok_learning": ["gemini"],  # Uses company keys
            "demo_mode": []  # No user keys required
        }
        
        # API key validation patterns
        self.key_patterns = {
            "anthropic": {"prefix": "sk-ant-", "min_length": 50},
            "bright_data": {"min_length": 20},
            "openai": {"prefix": "sk-", "min_length": 40},
            "gemini": {"min_length": 30}
        }
        
        logger.info("Enhanced API Key Management initialized")
    
    async def get_user_api_keys(self, user_id: str) -> Dict[str, Any]:
        """Get all API keys for a user with status information"""
        
        try:
            # Get raw API keys from manager
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            
            if not user_keys:
                return {
                    "success": True,
                    "api_keys": [],
                    "demo_mode_available": True,
                    "message": "No API keys configured. You can use demo mode."
                }
            
            # Format keys for frontend
            formatted_keys = []
            for provider, key_data in user_keys.items():
                if isinstance(key_data, str):
                    # Legacy format - just the key
                    key_info = await self._format_key_info(user_id, provider, key_data)
                else:
                    # New format with metadata
                    key_info = await self._format_key_info(user_id, provider, key_data.get("key", ""), key_data)
                
                formatted_keys.append(key_info)
            
            # Check if user has required keys for tools
            tool_availability = await self._check_tool_availability(user_keys)
            
            return {
                "success": True,
                "api_keys": formatted_keys,
                "tool_availability": tool_availability,
                "demo_mode_available": True,
                "total_keys": len(formatted_keys)
            }
            
        except Exception as e:
            logger.error(f"Failed to get user API keys: {str(e)}")
            return {
                "success": False,
                "error": "retrieval_failed",
                "message": "Failed to retrieve API keys"
            }
    
    async def add_api_key(
        self,
        user_id: str,
        provider: APIKeyProvider,
        api_key: str,
        nickname: Optional[str] = None,
        quota_limit: Optional[float] = None
    ) -> Dict[str, Any]:
        """Add or update an API key for a user"""
        
        try:
            # Validate API key format
            validation_result = await self._validate_api_key_format(provider, api_key)
            if not validation_result["valid"]:
                return {
                    "success": False,
                    "error": "invalid_format",
                    "message": validation_result["message"]
                }
            
            # Test API key functionality
            test_result = await self._test_api_key(provider, api_key)
            if not test_result["valid"]:
                return {
                    "success": False,
                    "error": "key_invalid",
                    "message": test_result["message"]
                }
            
            # Prepare key metadata
            key_metadata = {
                "nickname": nickname,
                "quota_limit": quota_limit,
                "created_at": datetime.now().isoformat(),
                "last_validated": datetime.now().isoformat(),
                "status": "valid"
            }
            
            # Store the key
            success = await self.api_key_manager.store_api_key(
                user_id=user_id,
                provider=provider.value,
                api_key=api_key,
                metadata=key_metadata
            )
            
            if not success:
                return {
                    "success": False,
                    "error": "storage_failed",
                    "message": "Failed to store API key securely"
                }
            
            # Update user profile to reflect API key configuration
            await self._update_user_api_status(user_id)
            
            return {
                "success": True,
                "message": f"{provider.value.title()} API key added successfully",
                "provider": provider.value,
                "masked_key": self._mask_api_key(api_key)
            }
            
        except Exception as e:
            logger.error(f"Failed to add API key: {str(e)}")
            return {
                "success": False,
                "error": "addition_failed",
                "message": "Failed to add API key"
            }
    
    async def update_api_key(
        self,
        user_id: str,
        provider: APIKeyProvider,
        api_key: Optional[str] = None,
        nickname: Optional[str] = None,
        quota_limit: Optional[float] = None
    ) -> Dict[str, Any]:
        """Update an existing API key"""
        
        try:
            # Get existing key data
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            if not user_keys or provider.value not in user_keys:
                return {
                    "success": False,
                    "error": "key_not_found",
                    "message": f"No {provider.value} API key found to update"
                }
            
            existing_key_data = user_keys[provider.value]
            
            # Prepare update data
            if api_key:
                # Validate new API key
                validation_result = await self._validate_api_key_format(provider, api_key)
                if not validation_result["valid"]:
                    return {
                        "success": False,
                        "error": "invalid_format",
                        "message": validation_result["message"]
                    }
                
                # Test new API key
                test_result = await self._test_api_key(provider, api_key)
                if not test_result["valid"]:
                    return {
                        "success": False,
                        "error": "key_invalid",
                        "message": test_result["message"]
                    }
            else:
                # Use existing key
                api_key = existing_key_data.get("key") if isinstance(existing_key_data, dict) else existing_key_data
            
            # Prepare metadata
            if isinstance(existing_key_data, dict):
                key_metadata = existing_key_data.copy()
            else:
                key_metadata = {"created_at": datetime.now().isoformat()}
            
            if nickname is not None:
                key_metadata["nickname"] = nickname
            if quota_limit is not None:
                key_metadata["quota_limit"] = quota_limit
            
            key_metadata["updated_at"] = datetime.now().isoformat()
            key_metadata["last_validated"] = datetime.now().isoformat()
            
            # Update the key
            success = await self.api_key_manager.store_api_key(
                user_id=user_id,
                provider=provider.value,
                api_key=api_key,
                metadata=key_metadata
            )
            
            if not success:
                return {
                    "success": False,
                    "error": "update_failed",
                    "message": "Failed to update API key"
                }
            
            return {
                "success": True,
                "message": f"{provider.value.title()} API key updated successfully",
                "provider": provider.value,
                "masked_key": self._mask_api_key(api_key)
            }
            
        except Exception as e:
            logger.error(f"Failed to update API key: {str(e)}")
            return {
                "success": False,
                "error": "update_failed",
                "message": "Failed to update API key"
            }
    
    async def delete_api_key(self, user_id: str, provider: APIKeyProvider) -> Dict[str, Any]:
        """Delete an API key for a user"""
        
        try:
            # Check if key exists
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            if not user_keys or provider.value not in user_keys:
                return {
                    "success": False,
                    "error": "key_not_found",
                    "message": f"No {provider.value} API key found to delete"
                }
            
            # Delete the key
            success = await self.api_key_manager.delete_api_key(user_id, provider.value)
            
            if not success:
                return {
                    "success": False,
                    "error": "deletion_failed",
                    "message": "Failed to delete API key"
                }
            
            # Update user profile
            await self._update_user_api_status(user_id)
            
            return {
                "success": True,
                "message": f"{provider.value.title()} API key deleted successfully",
                "provider": provider.value
            }
            
        except Exception as e:
            logger.error(f"Failed to delete API key: {str(e)}")
            return {
                "success": False,
                "error": "deletion_failed",
                "message": "Failed to delete API key"
            }
    
    async def validate_api_keys(self, user_id: str) -> Dict[str, Any]:
        """Validate all API keys for a user"""
        
        try:
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            if not user_keys:
                return {
                    "success": True,
                    "validation_results": [],
                    "message": "No API keys to validate"
                }
            
            validation_results = []
            
            for provider, key_data in user_keys.items():
                api_key = key_data.get("key") if isinstance(key_data, dict) else key_data
                
                result = await self._test_api_key(provider, api_key)
                validation_results.append({
                    "provider": provider,
                    "valid": result["valid"],
                    "status": result.get("status", "unknown"),
                    "message": result.get("message", ""),
                    "tested_at": datetime.now().isoformat()
                })
            
            return {
                "success": True,
                "validation_results": validation_results,
                "total_keys": len(validation_results),
                "valid_keys": len([r for r in validation_results if r["valid"]])
            }
            
        except Exception as e:
            logger.error(f"Failed to validate API keys: {str(e)}")
            return {
                "success": False,
                "error": "validation_failed",
                "message": "Failed to validate API keys"
            }
    
    async def get_demo_mode_config(self, user_id: str) -> Dict[str, Any]:
        """Get demo mode configuration and usage"""
        
        try:
            # Get user's demo usage from database
            demo_usage = await self._get_demo_usage(user_id)
            
            # Check if user has valid API keys
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            has_valid_keys = bool(user_keys and len(user_keys) > 0)
            
            demo_config = DemoModeConfig()
            
            return {
                "success": True,
                "demo_mode": {
                    "enabled": demo_config.enabled,
                    "daily_limit": demo_config.daily_limit,
                    "monthly_limit": demo_config.monthly_limit,
                    "daily_used": demo_usage.get("daily_used", 0),
                    "monthly_used": demo_usage.get("monthly_used", 0),
                    "features_limited": demo_config.features_limited,
                    "can_use_demo": demo_usage.get("daily_used", 0) < demo_config.daily_limit,
                    "has_own_keys": has_valid_keys,
                    "recommended_action": "configure_keys" if not has_valid_keys else "use_own_keys"
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get demo mode config: {str(e)}")
            return {
                "success": False,
                "error": "config_failed",
                "message": "Failed to get demo mode configuration"
            }
    
    async def _format_key_info(
        self,
        user_id: str,
        provider: str,
        api_key: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> APIKeyInfo:
        """Format API key information for frontend"""
        
        metadata = metadata or {}
        
        # Validate key status
        validation_result = await self._test_api_key(provider, api_key)
        status = APIKeyStatus.VALID if validation_result["valid"] else APIKeyStatus.INVALID
        
        return APIKeyInfo(
            provider=provider,
            nickname=metadata.get("nickname"),
            status=status,
            masked_key=self._mask_api_key(api_key),
            quota_used=metadata.get("quota_used"),
            quota_limit=metadata.get("quota_limit"),
            last_validated=datetime.fromisoformat(metadata.get("last_validated", datetime.now().isoformat())),
            created_at=datetime.fromisoformat(metadata.get("created_at", datetime.now().isoformat())),
            updated_at=datetime.fromisoformat(metadata["updated_at"]) if metadata.get("updated_at") else None
        )
    
    def _mask_api_key(self, api_key: str) -> str:
        """Mask API key for display"""
        if len(api_key) <= 8:
            return "*" * len(api_key)
        return api_key[:4] + "*" * (len(api_key) - 8) + api_key[-4:]
    
    async def _validate_api_key_format(self, provider: APIKeyProvider, api_key: str) -> Dict[str, Any]:
        """Validate API key format"""
        
        pattern = self.key_patterns.get(provider.value, {})
        
        # Check minimum length
        min_length = pattern.get("min_length", 10)
        if len(api_key) < min_length:
            return {
                "valid": False,
                "message": f"API key must be at least {min_length} characters long"
            }
        
        # Check prefix if required
        prefix = pattern.get("prefix")
        if prefix and not api_key.startswith(prefix):
            return {
                "valid": False,
                "message": f"API key must start with '{prefix}'"
            }
        
        return {"valid": True}
    
    async def _test_api_key(self, provider: str, api_key: str) -> Dict[str, Any]:
        """Test API key functionality"""
        
        try:
            # Use existing validation from api_key_manager
            is_valid = await self.api_key_manager.validate_api_key(provider, api_key)
            
            if is_valid:
                return {
                    "valid": True,
                    "status": "active",
                    "message": "API key is valid and active"
                }
            else:
                return {
                    "valid": False,
                    "status": "invalid",
                    "message": "API key validation failed"
                }
                
        except Exception as e:
            logger.error(f"API key test failed for {provider}: {str(e)}")
            return {
                "valid": False,
                "status": "error",
                "message": "Failed to test API key"
            }
    
    async def _check_tool_availability(self, user_keys: Dict[str, Any]) -> Dict[str, bool]:
        """Check which tools are available based on user's API keys"""
        
        availability = {}
        
        for tool, required_providers in self.tool_requirements.items():
            if not required_providers:  # Demo mode - no keys required
                availability[tool] = True
            else:
                # Check if all required providers are available
                has_all_keys = all(provider in user_keys for provider in required_providers)
                availability[tool] = has_all_keys
        
        return availability
    
    async def _update_user_api_status(self, user_id: str):
        """Update user's API configuration status"""
        
        try:
            user_keys = await self.api_key_manager.get_user_api_keys(user_id)
            has_keys = bool(user_keys and len(user_keys) > 0)
            
            # Update user profile with API status
            await self.user_manager.update_user_profile(user_id, {
                "api_keys_configured": has_keys,
                "api_keys_count": len(user_keys) if user_keys else 0,
                "last_api_update": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"Failed to update user API status: {str(e)}")
    
    async def _get_demo_usage(self, user_id: str) -> Dict[str, int]:
        """Get user's demo mode usage statistics"""
        
        try:
            # In a real implementation, this would query the database
            # For now, return default values
            return {
                "daily_used": 0,
                "monthly_used": 0,
                "last_reset_date": datetime.now().date().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get demo usage: {str(e)}")
            return {"daily_used": 0, "monthly_used": 0}
