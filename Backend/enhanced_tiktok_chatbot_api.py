"""
Enhanced TikTok Learning Chatbot API
Multimodal chat interface with agentic RAG system for TikTok Shop learning
"""

import os
import json
import logging
import base64
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from fastapi import HTTPException, UploadFile

from tiktok_rag_integration import TikTokRAGIntegration
from api_key_management import APIKeyManager
from conversational_rag_system import ConversationalRAGSystem

logger = logging.getLogger(__name__)

class MessageType(str, Enum):
    """Chat message types"""
    TEXT = "text"
    IMAGE = "image"
    MULTIMODAL = "multimodal"

class ChatMessage(BaseModel):
    """Chat message model matching frontend expectations"""
    type: MessageType = Field(..., description="Message type")
    content: str = Field(..., description="Text content")
    images: Optional[List[str]] = Field(None, description="Base64 encoded images")
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str = Field(..., description="User identifier")

class ChatResponse(BaseModel):
    """Chat response model for frontend"""
    message: str = Field(..., description="AI response message")
    sources: Optional[List[Dict[str, Any]]] = Field(None, description="Knowledge sources")
    suggestions: Optional[List[str]] = Field(None, description="Follow-up suggestions")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    confidence: Optional[float] = Field(None, description="Response confidence")

class EnhancedTikTokChatbotAPI:
    """Enhanced TikTok learning chatbot with multimodal support"""
    
    def __init__(self, api_key_manager: APIKeyManager):
        self.api_key_manager = api_key_manager
        self.tiktok_rag = TikTokRAGIntegration(api_key_manager)
        self.conversational_rag = ConversationalRAGSystem()
        
        # Company Gemini API key for TikTok chatbot (always use company keys)
        self.company_gemini_key = os.getenv("COMPANY_GEMINI_API_KEY")
        if not self.company_gemini_key:
            logger.warning("Company Gemini API key not found - TikTok chatbot functionality limited")
        
        # Chat session storage (in production, use Redis or database)
        self.chat_sessions = {}
        
        logger.info("Enhanced TikTok Chatbot API initialized")
    
    async def initialize_chat_session(
        self,
        user_id: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Initialize or retrieve chat session"""
        
        if not session_id:
            session_id = f"tiktok_chat_{user_id}_{int(datetime.now().timestamp())}"
        
        # Check if session exists
        if session_id not in self.chat_sessions:
            # Initialize new chat session with TikTok RAG context
            rag_context = await self.tiktok_rag.initialize_rag_context()
            
            self.chat_sessions[session_id] = {
                "user_id": user_id,
                "session_id": session_id,
                "created_at": datetime.now(),
                "last_activity": datetime.now(),
                "messages": [],
                "rag_context": rag_context,
                "conversation_memory": []
            }
        
        return {
            "success": True,
            "session_id": session_id,
            "message": "Chat session initialized for TikTok Shop learning"
        }
    
    async def process_chat_message(
        self,
        user_id: str,
        session_id: str,
        message: str,
        images: Optional[List[str]] = None,
        message_type: MessageType = MessageType.TEXT
    ) -> Dict[str, Any]:
        """Process chat message with multimodal support"""
        
        try:
            # Ensure chat session exists
            if session_id not in self.chat_sessions:
                await self.initialize_chat_session(user_id, session_id)
            
            session = self.chat_sessions[session_id]
            
            # Create chat message
            chat_message = ChatMessage(
                type=message_type,
                content=message,
                images=images,
                user_id=user_id
            )
            
            # Add to session history
            session["messages"].append({
                "role": "user",
                "content": message,
                "images": images,
                "timestamp": datetime.now().isoformat(),
                "type": message_type.value
            })
            
            # Process with TikTok RAG system
            rag_response = await self._process_with_tiktok_rag(
                user_id=user_id,
                session=session,
                message=message,
                images=images,
                message_type=message_type
            )
            
            if not rag_response.get("success"):
                return rag_response
            
            # Add AI response to session
            ai_response = rag_response["response"]
            session["messages"].append({
                "role": "assistant",
                "content": ai_response.message,
                "sources": ai_response.sources,
                "timestamp": datetime.now().isoformat(),
                "metadata": ai_response.metadata
            })
            
            # Update session activity
            session["last_activity"] = datetime.now()
            
            return {
                "success": True,
                "response": ai_response.dict(),
                "session_info": {
                    "session_id": session_id,
                    "message_count": len(session["messages"])
                }
            }
            
        except Exception as e:
            logger.error(f"Chat message processing failed: {str(e)}")
            return {
                "success": False,
                "error": "processing_failed",
                "message": "Failed to process your message. Please try again."
            }
    
    async def _process_with_tiktok_rag(
        self,
        user_id: str,
        session: Dict[str, Any],
        message: str,
        images: Optional[List[str]] = None,
        message_type: MessageType = MessageType.TEXT
    ) -> Dict[str, Any]:
        """Process message with TikTok RAG system"""
        
        try:
            # Check if company Gemini key is available
            if not self.company_gemini_key:
                return {
                    "success": False,
                    "error": "service_unavailable",
                    "message": "TikTok learning chatbot is temporarily unavailable"
                }
            
            # Prepare context from conversation history
            conversation_context = self._build_conversation_context(session["messages"])
            
            # Process based on message type
            if message_type == MessageType.TEXT:
                response = await self.tiktok_rag.process_text_query(
                    user_id=user_id,
                    query=message,
                    conversation_context=conversation_context,
                    use_company_keys=True  # Always use company keys for TikTok chatbot
                )
            
            elif message_type == MessageType.IMAGE and images:
                response = await self.tiktok_rag.process_image_query(
                    user_id=user_id,
                    query=message,
                    images=images,
                    conversation_context=conversation_context,
                    use_company_keys=True
                )
            
            elif message_type == MessageType.MULTIMODAL:
                response = await self.tiktok_rag.process_multimodal_query(
                    user_id=user_id,
                    text_query=message,
                    images=images or [],
                    conversation_context=conversation_context,
                    use_company_keys=True
                )
            
            else:
                return {
                    "success": False,
                    "error": "unsupported_message_type",
                    "message": f"Message type '{message_type}' not supported"
                }
            
            if not response.get("success"):
                return response
            
            # Format response for frontend
            formatted_response = await self._format_rag_response(
                response["rag_result"],
                message,
                images
            )
            
            return {
                "success": True,
                "response": formatted_response
            }
            
        except Exception as e:
            logger.error(f"TikTok RAG processing failed: {str(e)}")
            return {
                "success": False,
                "error": "rag_processing_failed",
                "message": "Failed to process your question with TikTok knowledge base"
            }
    
    def _build_conversation_context(self, messages: List[Dict[str, Any]]) -> str:
        """Build conversation context from message history"""
        
        # Limit to last 10 messages to avoid token limits
        recent_messages = messages[-10:] if len(messages) > 10 else messages
        
        context_parts = []
        for msg in recent_messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "user":
                context_parts.append(f"User: {content}")
            elif role == "assistant":
                context_parts.append(f"Assistant: {content}")
        
        return "\n".join(context_parts)
    
    async def _format_rag_response(
        self,
        rag_result: Dict[str, Any],
        original_query: str,
        images: Optional[List[str]] = None
    ) -> ChatResponse:
        """Format RAG response for frontend consumption"""
        
        try:
            # Extract response components
            answer = rag_result.get("answer", "I couldn't find a specific answer to your question.")
            sources = rag_result.get("sources", [])
            confidence = rag_result.get("confidence", 0.7)
            
            # Generate follow-up suggestions based on query
            suggestions = await self._generate_follow_up_suggestions(original_query, rag_result)
            
            # Format sources for frontend
            formatted_sources = []
            for source in sources:
                formatted_sources.append({
                    "title": source.get("title", "TikTok Knowledge Base"),
                    "content": source.get("content", "")[:200] + "...",
                    "url": source.get("url", ""),
                    "relevance_score": source.get("relevance_score", 0.5)
                })
            
            # Prepare metadata
            metadata = {
                "query_type": "multimodal" if images else "text",
                "processing_time": rag_result.get("processing_time", 0),
                "knowledge_sources_used": len(sources),
                "timestamp": datetime.now().isoformat()
            }
            
            return ChatResponse(
                message=answer,
                sources=formatted_sources,
                suggestions=suggestions,
                metadata=metadata,
                confidence=confidence
            )
            
        except Exception as e:
            logger.error(f"Response formatting failed: {str(e)}")
            return ChatResponse(
                message="I processed your question but encountered an issue formatting the response.",
                sources=[],
                suggestions=["Could you rephrase your question?", "Try asking about TikTok Shop basics"],
                confidence=0.3
            )
    
    async def _generate_follow_up_suggestions(
        self,
        query: str,
        rag_result: Dict[str, Any]
    ) -> List[str]:
        """Generate contextual follow-up suggestions"""
        
        # Default suggestions based on common TikTok topics
        default_suggestions = [
            "How do I optimize my TikTok Shop product listings?",
            "What are the best practices for TikTok Shop marketing?",
            "Tell me about TikTok Shop analytics and metrics",
            "How do I handle TikTok Shop customer service?"
        ]
        
        # Try to generate contextual suggestions based on query
        try:
            query_lower = query.lower()
            
            if any(word in query_lower for word in ["product", "listing", "catalog"]):
                return [
                    "How do I improve my product photos for TikTok Shop?",
                    "What product categories perform best on TikTok Shop?",
                    "How do I write compelling product descriptions?"
                ]
            
            elif any(word in query_lower for word in ["marketing", "promotion", "advertising"]):
                return [
                    "What's the best time to post TikTok Shop content?",
                    "How do I create viral TikTok Shop videos?",
                    "What are effective TikTok Shop hashtag strategies?"
                ]
            
            elif any(word in query_lower for word in ["analytics", "metrics", "performance"]):
                return [
                    "How do I track TikTok Shop conversion rates?",
                    "What metrics should I monitor for TikTok Shop success?",
                    "How do I analyze my TikTok Shop audience?"
                ]
            
            elif any(word in query_lower for word in ["shipping", "fulfillment", "orders"]):
                return [
                    "What are TikTok Shop shipping requirements?",
                    "How do I handle TikTok Shop returns?",
                    "What fulfillment options work best for TikTok Shop?"
                ]
            
        except Exception as e:
            logger.error(f"Suggestion generation failed: {str(e)}")
        
        return default_suggestions[:3]  # Return first 3 default suggestions
    
    async def get_chat_history(
        self,
        user_id: str,
        session_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get chat history for a session"""
        
        if session_id not in self.chat_sessions:
            return {
                "success": False,
                "error": "session_not_found",
                "message": "Chat session not found"
            }
        
        session = self.chat_sessions[session_id]
        
        # Verify user access
        if session["user_id"] != user_id:
            return {
                "success": False,
                "error": "access_denied",
                "message": "Access denied to this chat session"
            }
        
        # Get recent messages
        messages = session["messages"][-limit:] if len(session["messages"]) > limit else session["messages"]
        
        return {
            "success": True,
            "session_id": session_id,
            "messages": messages,
            "total_messages": len(session["messages"]),
            "created_at": session["created_at"].isoformat(),
            "last_activity": session["last_activity"].isoformat()
        }
    
    async def clear_chat_session(
        self,
        user_id: str,
        session_id: str
    ) -> Dict[str, Any]:
        """Clear chat session"""
        
        if session_id not in self.chat_sessions:
            return {
                "success": False,
                "error": "session_not_found",
                "message": "Chat session not found"
            }
        
        session = self.chat_sessions[session_id]
        
        # Verify user access
        if session["user_id"] != user_id:
            return {
                "success": False,
                "error": "access_denied",
                "message": "Access denied to this chat session"
            }
        
        # Clear messages but keep session metadata
        session["messages"] = []
        session["conversation_memory"] = []
        session["last_activity"] = datetime.now()
        
        return {
            "success": True,
            "message": "Chat session cleared successfully"
        }
    
    async def get_user_sessions(self, user_id: str) -> Dict[str, Any]:
        """Get all chat sessions for a user"""
        
        user_sessions = []
        for session_id, session in self.chat_sessions.items():
            if session["user_id"] == user_id:
                user_sessions.append({
                    "session_id": session_id,
                    "created_at": session["created_at"].isoformat(),
                    "last_activity": session["last_activity"].isoformat(),
                    "message_count": len(session["messages"])
                })
        
        # Sort by last activity
        user_sessions.sort(key=lambda x: x["last_activity"], reverse=True)
        
        return {
            "success": True,
            "sessions": user_sessions,
            "total_sessions": len(user_sessions)
        }
