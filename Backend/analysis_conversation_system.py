"""
Analysis Conversation System with Cached Augmented Generation (CAG)
Interactive conversations about product analysis results using cached data
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
from pydantic import BaseModel, Field
import hashlib

from api_key_management import APIKeyManager

logger = logging.getLogger(__name__)

class ConversationRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"

class AnalysisConversationMessage(BaseModel):
    """Message in analysis conversation"""
    role: ConversationRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Optional[Dict[str, Any]] = None

class CachedAnalysisData(BaseModel):
    """Cached analysis data structure with scraped data focus"""
    analysis_id: str
    user_id: str
    analysis_type: str
    platform: str
    country: str
    original_results: Dict[str, Any]
    scraped_data: Dict[str, Any]  # Raw scraped data from API calls
    processed_insights: List[str]
    processed_recommendations: List[str]
    csv_data: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    data_source_hash: str  # Hash of scraped data to detect changes
    api_calls_made: int  # Track number of API calls
    last_api_call: datetime  # When data was last fetched
    cached_at: datetime
    expires_at: datetime

class AnalysisConversationSession(BaseModel):
    """Analysis conversation session"""
    session_id: str
    user_id: str
    analysis_id: str
    created_at: datetime
    last_activity: datetime
    messages: List[AnalysisConversationMessage]
    context_summary: Optional[str] = None

class AnalysisConversationSystem:
    """System for interactive conversations about product analysis results"""
    
    def __init__(self, api_key_manager: APIKeyManager):
        self.api_key_manager = api_key_manager
        
        # Cache storage (in production, use Redis or database)
        self.analysis_cache: Dict[str, CachedAnalysisData] = {}
        self.conversation_sessions: Dict[str, AnalysisConversationSession] = {}
        
        # Cache settings
        self.cache_expiry_hours = 24
        self.max_conversation_history = 50
        
        logger.info("Analysis Conversation System initialized")
    
    async def cache_analysis_results(
        self,
        user_id: str,
        analysis_type: str,
        platform: str,
        country: str,
        results: Dict[str, Any],
        scraped_data: Dict[str, Any] = None
    ) -> str:
        """Cache analysis results with scraped data for conversation use"""
        
        try:
            # Generate stable analysis ID based on user, tool, platform, country
            base_analysis_id = self._generate_stable_analysis_id(user_id, analysis_type, platform, country)
            
            # Extract structured data from results
            result_data = results.get("result", {})
            
            # Extract or use provided scraped data
            if scraped_data is None:
                scraped_data = results.get("metadata", {}).get("scraped_data", {})
            
            # Generate hash of scraped data to detect changes
            scraped_data_hash = self._generate_data_hash(scraped_data)
            
            # Check if we have existing cached data for this analysis combination
            existing_cached = self.analysis_cache.get(base_analysis_id)
            
            if existing_cached:
                # Check if scraped data has changed
                if existing_cached.data_source_hash != scraped_data_hash:
                    logger.info(f"Scraped data changed for {base_analysis_id}, updating cache...")
                    
                    # Update existing sessions to notify about data refresh
                    await self._notify_sessions_of_data_refresh(base_analysis_id)
                else:
                    logger.info(f"Scraped data unchanged for {base_analysis_id}, using existing cache")
                    return base_analysis_id
            
            # Create new cached data with scraped data focus
            cached_data = CachedAnalysisData(
                analysis_id=base_analysis_id,
                user_id=user_id,
                analysis_type=analysis_type,
                platform=platform,
                country=country,
                original_results=results,
                scraped_data=scraped_data,
                processed_insights=result_data.get("insights", []),
                processed_recommendations=result_data.get("recommendations", []),
                csv_data=result_data.get("csvData", []),
                metrics=result_data.get("metrics", {}),
                data_source_hash=scraped_data_hash,
                api_calls_made=existing_cached.api_calls_made + 1 if existing_cached else 1,
                last_api_call=datetime.now(),
                cached_at=datetime.now(),
                expires_at=datetime.now() + timedelta(hours=self.cache_expiry_hours)
            )
            
            self.analysis_cache[base_analysis_id] = cached_data
            
            logger.info(f"Cached analysis results with scraped data: {base_analysis_id} (API calls: {cached_data.api_calls_made})")
            return base_analysis_id
            
        except Exception as e:
            logger.error(f"Failed to cache analysis results: {str(e)}")
            raise
    
    async def start_analysis_conversation(
        self,
        user_id: str,
        analysis_id: str
    ) -> Dict[str, Any]:
        """Start a new conversation about cached analysis"""
        
        try:
            # Check if analysis exists in cache
            if analysis_id not in self.analysis_cache:
                return {
                    "success": False,
                    "error": "analysis_not_found",
                    "message": "Analysis data not found in cache. Please run the analysis again."
                }
            
            cached_analysis = self.analysis_cache[analysis_id]
            
            # Verify ownership
            if cached_analysis.user_id != user_id:
                return {
                    "success": False,
                    "error": "access_denied",
                    "message": "Access denied to this analysis"
                }
            
            # Check if cache has expired
            if datetime.now() > cached_analysis.expires_at:
                del self.analysis_cache[analysis_id]
                return {
                    "success": False,
                    "error": "cache_expired",
                    "message": "Analysis data has expired. Please run the analysis again."
                }
            
            # Generate session ID
            session_id = f"conv_{analysis_id}_{int(datetime.now().timestamp())}"
            
            # Create conversation session
            session = AnalysisConversationSession(
                session_id=session_id,
                user_id=user_id,
                analysis_id=analysis_id,
                created_at=datetime.now(),
                last_activity=datetime.now(),
                messages=[]
            )
            
            self.conversation_sessions[session_id] = session
            
            # Generate welcome message with analysis summary
            welcome_message = await self._generate_welcome_message(cached_analysis)
            
            session.messages.append(AnalysisConversationMessage(
                role=ConversationRole.ASSISTANT,
                content=welcome_message,
                metadata={"message_type": "welcome"}
            ))
            
            return {
                "success": True,
                "session_id": session_id,
                "analysis_summary": {
                    "analysis_type": cached_analysis.analysis_type,
                    "platform": cached_analysis.platform,
                    "country": cached_analysis.country,
                    "total_products": len(cached_analysis.csv_data),
                    "key_insights_count": len(cached_analysis.processed_insights)
                },
                "welcome_message": welcome_message
            }
            
        except Exception as e:
            logger.error(f"Failed to start analysis conversation: {str(e)}")
            return {
                "success": False,
                "error": "session_creation_failed",
                "message": "Failed to start conversation session"
            }
    
    async def process_conversation_message(
        self,
        user_id: str,
        session_id: str,
        message: str,
        use_company_keys: bool = True
    ) -> Dict[str, Any]:
        """Process user message in analysis conversation"""
        
        try:
            # Validate session
            if session_id not in self.conversation_sessions:
                return {
                    "success": False,
                    "error": "session_not_found",
                    "message": "Conversation session not found"
                }
            
            session = self.conversation_sessions[session_id]
            
            # Verify ownership
            if session.user_id != user_id:
                return {
                    "success": False,
                    "error": "access_denied",
                    "message": "Access denied to this conversation"
                }
            
            # Get cached analysis data
            cached_analysis = self.analysis_cache.get(session.analysis_id)
            if not cached_analysis:
                return {
                    "success": False,
                    "error": "analysis_data_lost",
                    "message": "Analysis data is no longer available"
                }
            
            # Add user message to session
            session.messages.append(AnalysisConversationMessage(
                role=ConversationRole.USER,
                content=message
            ))
            
            # Generate AI response using CAG
            ai_response = await self._generate_cag_response(
                user_message=message,
                cached_analysis=cached_analysis,
                conversation_history=session.messages[-10:],  # Last 10 messages for context
                use_company_keys=use_company_keys,
                user_id=user_id
            )
            
            if not ai_response.get("success"):
                return ai_response
            
            # Add AI response to session
            session.messages.append(AnalysisConversationMessage(
                role=ConversationRole.ASSISTANT,
                content=ai_response["response"],
                metadata=ai_response.get("metadata", {})
            ))
            
            # Update session activity
            session.last_activity = datetime.now()
            
            # Limit conversation history
            if len(session.messages) > self.max_conversation_history:
                session.messages = session.messages[-self.max_conversation_history:]
            
            return {
                "success": True,
                "response": ai_response["response"],
                "suggestions": ai_response.get("suggestions", []),
                "metadata": {
                    "session_id": session_id,
                    "message_count": len(session.messages),
                    "analysis_type": cached_analysis.analysis_type
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to process conversation message: {str(e)}")
            return {
                "success": False,
                "error": "message_processing_failed",
                "message": "Failed to process your message"
            }
    
    async def _generate_cag_response(
        self,
        user_message: str,
        cached_analysis: CachedAnalysisData,
        conversation_history: List[AnalysisConversationMessage],
        use_company_keys: bool,
        user_id: str
    ) -> Dict[str, Any]:
        """Generate response using Cached Augmented Generation"""
        
        try:
            # Determine which API key to use based on business model
            api_key_to_use = None
            if use_company_keys:
                # Use company API key
                api_key_to_use = os.getenv("COMPANY_ANTHROPIC_API_KEY")
                if not api_key_to_use:
                    return {
                        "success": False,
                        "error": "company_key_unavailable",
                        "message": "Company API key is not available"
                    }
            else:
                # Use user's API key
                user_keys = await self.api_key_manager.get_user_api_keys(user_id)
                api_key_to_use = user_keys.get("anthropic", {}).get("key") if user_keys else None
                
                if not api_key_to_use:
                    return {
                        "success": False,
                        "error": "user_key_required",
                        "message": "Please configure your Anthropic API key or use demo mode"
                    }
            
            # Build context from cached analysis
            analysis_context = self._build_analysis_context(cached_analysis)
            
            # Build conversation context
            conversation_context = self._build_conversation_context(conversation_history)
            
            # Generate prompt for CAG
            prompt = self._build_cag_prompt(
                user_message=user_message,
                analysis_context=analysis_context,
                conversation_context=conversation_context,
                analysis_type=cached_analysis.analysis_type,
                platform=cached_analysis.platform,
                country=cached_analysis.country
            )
            
            # Make API call to generate response
            response = await self._call_llm_api(prompt, api_key_to_use)
            
            if not response.get("success"):
                return response
            
            # Generate contextual suggestions
            suggestions = await self._generate_contextual_suggestions(
                user_message=user_message,
                cached_analysis=cached_analysis
            )
            
            return {
                "success": True,
                "response": response["content"],
                "suggestions": suggestions,
                "metadata": {
                    "used_company_keys": use_company_keys,
                    "analysis_products_count": len(cached_analysis.csv_data),
                    "response_type": "cag_generated"
                }
            }
            
        except Exception as e:
            logger.error(f"CAG response generation failed: {str(e)}")
            return {
                "success": False,
                "error": "cag_generation_failed",
                "message": "Failed to generate contextual response"
            }
    
    def _build_analysis_context(self, cached_analysis: CachedAnalysisData) -> str:
        """Build analysis context for CAG prompt"""
        
        context_parts = [
            f"Analysis Type: {cached_analysis.analysis_type}",
            f"Platform: {cached_analysis.platform}",
            f"Country: {cached_analysis.country}",
            f"Total Products Analyzed: {len(cached_analysis.csv_data)}",
            "",
            "Key Insights:",
        ]
        
        for i, insight in enumerate(cached_analysis.processed_insights, 1):
            context_parts.append(f"{i}. {insight}")
        
        context_parts.append("\nRecommendations:")
        for i, rec in enumerate(cached_analysis.processed_recommendations, 1):
            context_parts.append(f"{i}. {rec}")
        
        if cached_analysis.metrics:
            context_parts.append(f"\nKey Metrics: {json.dumps(cached_analysis.metrics, indent=2)}")
        
        # Add sample of product data
        if cached_analysis.csv_data:
            context_parts.append(f"\nSample Products (first 5):")
            for i, product in enumerate(cached_analysis.csv_data[:5], 1):
                context_parts.append(f"{i}. {json.dumps(product)}")
        
        return "\n".join(context_parts)
    
    def _build_conversation_context(self, messages: List[AnalysisConversationMessage]) -> str:
        """Build conversation context from recent messages"""
        
        context_parts = []
        for msg in messages[-6:]:  # Last 6 messages for context
            role = "User" if msg.role == ConversationRole.USER else "Assistant"
            context_parts.append(f"{role}: {msg.content}")
        
        return "\n".join(context_parts)
    
    def _build_cag_prompt(
        self,
        user_message: str,
        analysis_context: str,
        conversation_context: str,
        analysis_type: str,
        platform: str,
        country: str
    ) -> str:
        """Build comprehensive CAG prompt"""
        
        return f"""You are an expert e-commerce consultant helping a beginner understand their product analysis results. You have access to cached analysis data and should provide detailed, actionable insights.

ANALYSIS CONTEXT:
{analysis_context}

CONVERSATION HISTORY:
{conversation_context}

USER QUESTION: {user_message}

INSTRUCTIONS:
1. Answer the user's question using the cached analysis data
2. Provide specific examples from the product data when relevant
3. Give beginner-friendly explanations for e-commerce concepts
4. Suggest specific actions they can take
5. If they ask about filters or specific products, reference the actual data
6. Focus on practical, actionable advice for a beginner e-commerce store
7. Use the metrics and insights to support your recommendations

RESPONSE FORMAT:
- Be conversational and helpful
- Use specific data points from the analysis
- Provide step-by-step guidance when appropriate
- Suggest follow-up questions they might want to ask

Response:"""
    
    async def _call_llm_api(self, prompt: str, api_key: str) -> Dict[str, Any]:
        """Make API call to LLM (Anthropic Claude)"""
        
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=api_key)
            
            response = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                temperature=0.7,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return {
                "success": True,
                "content": response.content[0].text,
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }
            
        except Exception as e:
            logger.error(f"LLM API call failed: {str(e)}")
            return {
                "success": False,
                "error": "llm_api_failed",
                "message": f"AI response generation failed: {str(e)}"
            }
    
    async def _generate_contextual_suggestions(
        self,
        user_message: str,
        cached_analysis: CachedAnalysisData
    ) -> List[str]:
        """Generate contextual follow-up suggestions"""
        
        message_lower = user_message.lower()
        analysis_type = cached_analysis.analysis_type
        
        # Context-aware suggestions based on user question and analysis type
        suggestions = []
        
        if analysis_type == "best_sellers":
            if any(word in message_lower for word in ["price", "pricing", "cost"]):
                suggestions = [
                    "What's the average profit margin for these products?",
                    "Which price range has the most competition?",
                    "How do I price my products competitively?"
                ]
            elif any(word in message_lower for word in ["competition", "competitor"]):
                suggestions = [
                    "Which products have the lowest competition?",
                    "How do I identify market gaps?",
                    "What makes these top sellers successful?"
                ]
            else:
                suggestions = [
                    "Which products should I focus on first?",
                    "What's the profit potential for these items?",
                    "How do I validate these product opportunities?"
                ]
        
        elif analysis_type == "gap_analysis":
            suggestions = [
                "Which gaps have the highest opportunity score?",
                "How do I validate these market gaps?",
                "What resources do I need to enter these gaps?"
            ]
        
        elif analysis_type == "price_analysis":
            suggestions = [
                "What's the optimal pricing strategy?",
                "How do I position against competitors?",
                "Which price points show the most demand?"
            ]
        
        # Default suggestions if no specific ones apply
        if not suggestions:
            suggestions = [
                "Can you explain this data in simpler terms?",
                "What should be my next steps?",
                "How do I validate these opportunities?"
            ]
        
        return suggestions[:3]  # Return top 3 suggestions
    
    async def _generate_welcome_message(self, cached_analysis: CachedAnalysisData) -> str:
        """Generate welcome message for analysis conversation"""
        
        analysis_type_names = {
            "best_sellers": "Best Sellers Analysis",
            "gap_analysis": "Market Gap Analysis", 
            "price_analysis": "Price Strategy Analysis"
        }
        
        analysis_name = analysis_type_names.get(cached_analysis.analysis_type, cached_analysis.analysis_type.title())
        
        return f"""Hi! I'm here to help you understand your {analysis_name} results for {cached_analysis.platform.title()} in {cached_analysis.country}.

I analyzed {len(cached_analysis.csv_data)} products and found {len(cached_analysis.processed_insights)} key insights. You can ask me anything about:

• Specific product recommendations
• Market opportunities and gaps  
• Pricing strategies
• Competition analysis
• Next steps for your e-commerce business

What would you like to explore first?"""
    
    def _generate_stable_analysis_id(
        self,
        user_id: str,
        analysis_type: str,
        platform: str,
        country: str
    ) -> str:
        """Generate stable analysis ID based on user, tool, platform, country"""
        
        # Create stable hash from key parameters (no timestamp)
        hash_input = f"{user_id}_{analysis_type}_{platform}_{country}"
        return hashlib.md5(hash_input.encode()).hexdigest()[:12]
    
    def _generate_data_hash(self, scraped_data: Dict[str, Any]) -> str:
        """Generate hash of scraped data to detect changes"""
        
        try:
            # Sort and serialize data for consistent hashing
            serialized_data = json.dumps(scraped_data, sort_keys=True, separators=(',', ':'))
            return hashlib.sha256(serialized_data.encode()).hexdigest()[:16]
        except Exception as e:
            logger.error(f"Failed to generate data hash: {str(e)}")
            return datetime.now().strftime("%Y%m%d%H%M%S")
    
    async def _notify_sessions_of_data_refresh(self, analysis_id: str):
        """Notify existing conversation sessions that data has been refreshed"""
        
        try:
            # Find sessions associated with this analysis
            affected_sessions = [
                session for session in self.conversation_sessions.values()
                if session.analysis_id == analysis_id
            ]
            
            # Add refresh notification message to each session
            for session in affected_sessions:
                refresh_message = AnalysisConversationMessage(
                    role=ConversationRole.ASSISTANT,
                    content="📊 **Data Updated!** I've just received fresh analysis data from your latest API call. The conversation will now use the most recent scraped data. Feel free to ask about the updated results!",
                    metadata={
                        "message_type": "data_refresh_notification",
                        "analysis_updated": True
                    }
                )
                session.messages.append(refresh_message)
                session.last_activity = datetime.now()
                
            logger.info(f"Notified {len(affected_sessions)} sessions about data refresh for analysis {analysis_id}")
            
        except Exception as e:
            logger.error(f"Failed to notify sessions of data refresh: {str(e)}")    
    
    def _generate_analysis_id(
        self,
        user_id: str,
        analysis_type: str,
        platform: str,
        country: str,
        results: Dict[str, Any]
    ) -> str:
        """Generate unique analysis ID (legacy method for compatibility)"""
        
        # Use stable ID generation
        return self._generate_stable_analysis_id(user_id, analysis_type, platform, country)
    
    async def get_conversation_history(
        self,
        user_id: str,
        session_id: str,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get conversation history"""
        
        if session_id not in self.conversation_sessions:
            return {
                "success": False,
                "error": "session_not_found",
                "message": "Conversation session not found"
            }
        
        session = self.conversation_sessions[session_id]
        
        if session.user_id != user_id:
            return {
                "success": False,
                "error": "access_denied",
                "message": "Access denied to this conversation"
            }
        
        messages = session.messages[-limit:] if len(session.messages) > limit else session.messages
        
        return {
            "success": True,
            "messages": [
                {
                    "role": msg.role.value,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "metadata": msg.metadata
                }
                for msg in messages
            ],
            "total_messages": len(session.messages)
        }
    
    async def clear_conversation(
        self,
        user_id: str,
        session_id: str
    ) -> Dict[str, Any]:
        """Clear conversation history but keep session"""
        
        if session_id not in self.conversation_sessions:
            return {
                "success": False,
                "error": "session_not_found",
                "message": "Conversation session not found"
            }
        
        session = self.conversation_sessions[session_id]
        
        if session.user_id != user_id:
            return {
                "success": False,
                "error": "access_denied", 
                "message": "Access denied to this conversation"
            }
        
        # Keep only the welcome message
        welcome_messages = [msg for msg in session.messages if msg.metadata and msg.metadata.get("message_type") == "welcome"]
        session.messages = welcome_messages
        session.last_activity = datetime.now()
        
        return {
            "success": True,
            "message": "Conversation history cleared"
        }
    
    async def get_cached_analysis_summary(
        self,
        user_id: str,
        analysis_id: str
    ) -> Dict[str, Any]:
        """Get summary of cached analysis"""
        
        if analysis_id not in self.analysis_cache:
            return {
                "success": False,
                "error": "analysis_not_found",
                "message": "Analysis not found in cache"
            }
        
        cached_analysis = self.analysis_cache[analysis_id]
        
        if cached_analysis.user_id != user_id:
            return {
                "success": False,
                "error": "access_denied",
                "message": "Access denied to this analysis"
            }
        
        return {
            "success": True,
            "analysis_summary": {
                "analysis_id": analysis_id,
                "analysis_type": cached_analysis.analysis_type,
                "platform": cached_analysis.platform,
                "country": cached_analysis.country,
                "total_products": len(cached_analysis.csv_data),
                "insights_count": len(cached_analysis.processed_insights),
                "recommendations_count": len(cached_analysis.processed_recommendations),
                "cached_at": cached_analysis.cached_at.isoformat(),
                "expires_at": cached_analysis.expires_at.isoformat()
            }
        }
