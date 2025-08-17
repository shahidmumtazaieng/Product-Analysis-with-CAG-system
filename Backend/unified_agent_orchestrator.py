"""
Unified Agent Orchestrator
Intelligently routes queries between TikTok RAG agent and Analytics agents
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum
from dataclasses import dataclass

from pydantic_ai import Agent, RunContext
from pydantic import BaseModel

from agentic_rag_system import rag_agent, AgentDependencies as RAGDependencies
from analytics_platform import AnalyticsAgentSystem, AnalysisType
from analytics_platform.analytics_agents import AnalyticsAgentDependencies

logger = logging.getLogger(__name__)


class QueryType(str, Enum):
    """Types of queries the orchestrator can handle"""
    TIKTOK_KNOWLEDGE = "tiktok_knowledge"
    ECOMMERCE_ANALYTICS = "ecommerce_analytics"
    HYBRID = "hybrid"
    CONVERSATION = "conversation"


class AgentType(str, Enum):
    """Available agent types"""
    TIKTOK_RAG = "tiktok_rag"
    ANALYTICS = "analytics"
    BOTH = "both"


@dataclass
class QueryContext:
    """Context information for query routing"""
    query: str
    user_id: str
    session_id: str
    conversation_history: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    preferences: Dict[str, Any]


@dataclass
class OrchestratorResponse:
    """Unified response from the orchestrator"""
    response: str
    sources: List[Dict[str, Any]]
    confidence: float
    agent_used: AgentType
    query_type: QueryType
    insights: List[str]
    ui_components: Optional[List[Dict[str, Any]]] = None
    analytics_data: Optional[Dict[str, Any]] = None
    execution_time: float = 0.0


class UnifiedAgentOrchestrator:
    """
    Central orchestrator that intelligently routes queries between different agent systems
    """
    
    def __init__(self):
        """Initialize the orchestrator with agent systems"""
        self.analytics_agents = AnalyticsAgentSystem()
        
        # Keywords for different query types
        self.tiktok_keywords = [
            "tiktok", "tik tok", "product hunting", "compliance", "reinstatement", 
            "tiktok shop", "creator fund", "fyp", "viral", "tiktok strategy",
            "tiktok trends", "tiktok algorithm", "tiktok marketing"
        ]
        
        self.analytics_keywords = [
            "best sellers", "price analysis", "competitor analysis", "market gap",
            "trend analysis", "demand forecast", "analytics", "data analysis",
            "market research", "competitive intelligence", "pricing strategy",
            "sales data", "market trends", "ecommerce analysis"
        ]
        
        self.hybrid_keywords = [
            "compare", "analyze", "research", "insights", "strategy",
            "recommendations", "optimization", "performance", "growth"
        ]
        
        logger.info("Unified Agent Orchestrator initialized")
    
    def classify_query(self, context: QueryContext) -> QueryType:
        """
        Classify the query to determine which agent(s) to use
        
        Args:
            context: Query context with user query and metadata
            
        Returns:
            QueryType indicating the best routing strategy
        """
        query_lower = context.query.lower()
        
        # Count keyword matches
        tiktok_matches = sum(1 for keyword in self.tiktok_keywords if keyword in query_lower)
        analytics_matches = sum(1 for keyword in self.analytics_keywords if keyword in query_lower)
        hybrid_matches = sum(1 for keyword in self.hybrid_keywords if keyword in query_lower)
        
        # Check conversation history for context
        recent_context = self._analyze_conversation_context(context.conversation_history)
        
        # Decision logic
        if tiktok_matches > analytics_matches and tiktok_matches > 0:
            if hybrid_matches > 0 or recent_context.get("has_analytics", False):
                return QueryType.HYBRID
            return QueryType.TIKTOK_KNOWLEDGE
        
        elif analytics_matches > tiktok_matches and analytics_matches > 0:
            if hybrid_matches > 0 or recent_context.get("has_tiktok", False):
                return QueryType.HYBRID
            return QueryType.ECOMMERCE_ANALYTICS
        
        elif hybrid_matches > 0:
            return QueryType.HYBRID
        
        elif recent_context.get("dominant_context"):
            # Follow the dominant context from conversation history
            return recent_context["dominant_context"]
        
        else:
            # Default to conversation mode for general queries
            return QueryType.CONVERSATION
    
    def _analyze_conversation_context(self, history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze conversation history to understand context"""
        if not history:
            return {}
        
        recent_messages = history[-5:]  # Look at last 5 messages
        tiktok_mentions = 0
        analytics_mentions = 0
        
        for message in recent_messages:
            content = message.get("content", "").lower()
            tiktok_mentions += sum(1 for kw in self.tiktok_keywords if kw in content)
            analytics_mentions += sum(1 for kw in self.analytics_keywords if kw in content)
        
        result = {
            "has_tiktok": tiktok_mentions > 0,
            "has_analytics": analytics_mentions > 0
        }
        
        if tiktok_mentions > analytics_mentions:
            result["dominant_context"] = QueryType.TIKTOK_KNOWLEDGE
        elif analytics_mentions > tiktok_mentions:
            result["dominant_context"] = QueryType.ECOMMERCE_ANALYTICS
        
        return result
    
    async def process_query(self, context: QueryContext) -> OrchestratorResponse:
        """
        Process a query using the appropriate agent(s)
        
        Args:
            context: Query context with all necessary information
            
        Returns:
            Unified response from the orchestrator
        """
        start_time = datetime.now()
        
        try:
            # Classify the query
            query_type = self.classify_query(context)
            logger.info(f"Query classified as: {query_type}")
            
            # Route to appropriate agent(s)
            if query_type == QueryType.TIKTOK_KNOWLEDGE:
                response = await self._handle_tiktok_query(context)
            elif query_type == QueryType.ECOMMERCE_ANALYTICS:
                response = await self._handle_analytics_query(context)
            elif query_type == QueryType.HYBRID:
                response = await self._handle_hybrid_query(context)
            else:
                response = await self._handle_conversation_query(context)
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            response.execution_time = execution_time
            
            logger.info(f"Query processed in {execution_time:.2f}s using {response.agent_used}")
            return response
            
        except Exception as e:
            logger.error(f"Query processing failed: {e}")
            return OrchestratorResponse(
                response=f"I apologize, but I encountered an error processing your query: {str(e)}",
                sources=[],
                confidence=0.0,
                agent_used=AgentType.BOTH,
                query_type=QueryType.CONVERSATION,
                insights=[],
                execution_time=(datetime.now() - start_time).total_seconds()
            )
    
    async def _handle_tiktok_query(self, context: QueryContext) -> OrchestratorResponse:
        """Handle TikTok-specific queries using the RAG agent"""
        try:
            # Prepare RAG dependencies
            rag_deps = RAGDependencies(
                session_id=context.session_id,
                user_id=context.user_id,
                search_preferences=context.preferences.get("search", {}),
                focus_areas=context.preferences.get("tiktok_areas", [])
            )
            
            # Run the TikTok RAG agent
            result = await rag_agent.run(
                context.query,
                deps=rag_deps
            )
            
            # Extract information from the result
            response_text = result.data if hasattr(result, 'data') else str(result)
            
            return OrchestratorResponse(
                response=response_text,
                sources=[], # Would be populated from RAG result
                confidence=0.8,
                agent_used=AgentType.TIKTOK_RAG,
                query_type=QueryType.TIKTOK_KNOWLEDGE,
                insights=[]
            )
            
        except Exception as e:
            logger.error(f"TikTok RAG query failed: {e}")
            raise
    
    async def _handle_analytics_query(self, context: QueryContext) -> OrchestratorResponse:
        """Handle analytics-specific queries"""
        try:
            # Determine analysis type from query
            analysis_type = self._determine_analysis_type(context.query)
            
            # For now, return a structured response
            # In a full implementation, this would call the analytics agents
            return OrchestratorResponse(
                response=f"I'll help you with {analysis_type} analysis. This would integrate with your analytics platform to provide detailed insights.",
                sources=[],
                confidence=0.7,
                agent_used=AgentType.ANALYTICS,
                query_type=QueryType.ECOMMERCE_ANALYTICS,
                insights=[f"Analysis type identified: {analysis_type}"],
                analytics_data={"analysis_type": analysis_type}
            )
            
        except Exception as e:
            logger.error(f"Analytics query failed: {e}")
            raise
    
    async def _handle_hybrid_query(self, context: QueryContext) -> OrchestratorResponse:
        """Handle queries that require both TikTok and analytics insights"""
        try:
            # Run both agents in parallel
            tiktok_task = asyncio.create_task(self._handle_tiktok_query(context))
            analytics_task = asyncio.create_task(self._handle_analytics_query(context))
            
            # Wait for both to complete
            tiktok_result, analytics_result = await asyncio.gather(
                tiktok_task, analytics_task, return_exceptions=True
            )
            
            # Combine results
            combined_response = self._combine_responses(
                context.query, tiktok_result, analytics_result
            )
            
            return OrchestratorResponse(
                response=combined_response,
                sources=[],
                confidence=0.9,
                agent_used=AgentType.BOTH,
                query_type=QueryType.HYBRID,
                insights=["Combined TikTok knowledge and analytics insights"],
                analytics_data=getattr(analytics_result, 'analytics_data', None) if not isinstance(analytics_result, Exception) else None
            )
            
        except Exception as e:
            logger.error(f"Hybrid query failed: {e}")
            raise
    
    async def _handle_conversation_query(self, context: QueryContext) -> OrchestratorResponse:
        """Handle general conversation queries"""
        return OrchestratorResponse(
            response="I can help you with TikTok Shop knowledge, e-commerce analytics, or general questions. What would you like to know?",
            sources=[],
            confidence=0.5,
            agent_used=AgentType.BOTH,
            query_type=QueryType.CONVERSATION,
            insights=["Ready to assist with TikTok or analytics questions"]
        )
    
    def _determine_analysis_type(self, query: str) -> str:
        """Determine the type of analytics analysis needed"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["best sell", "top product", "popular"]):
            return "best_sellers"
        elif any(word in query_lower for word in ["gap", "opportunity", "niche"]):
            return "gap_analysis"
        elif any(word in query_lower for word in ["price", "pricing", "cost"]):
            return "price_analysis"
        elif any(word in query_lower for word in ["trend", "trending", "pattern"]):
            return "trend_analysis"
        elif any(word in query_lower for word in ["competitor", "competition", "rival"]):
            return "competitor_analysis"
        elif any(word in query_lower for word in ["demand", "forecast", "predict"]):
            return "demand_forecast"
        else:
            return "general_analysis"
    
    def _combine_responses(
        self, 
        query: str, 
        tiktok_result: OrchestratorResponse, 
        analytics_result: OrchestratorResponse
    ) -> str:
        """Combine responses from TikTok and analytics agents"""
        if isinstance(tiktok_result, Exception) and isinstance(analytics_result, Exception):
            return "I encountered errors with both analysis systems. Please try rephrasing your question."
        
        elif isinstance(tiktok_result, Exception):
            return f"Based on analytics insights: {analytics_result.response}"
        
        elif isinstance(analytics_result, Exception):
            return f"Based on TikTok knowledge: {tiktok_result.response}"
        
        else:
            return f"""Based on my analysis combining TikTok knowledge and market analytics:

**TikTok Insights:**
{tiktok_result.response}

**Market Analytics:**
{analytics_result.response}

**Combined Recommendations:**
By combining TikTok-specific strategies with market data, I can provide more comprehensive insights for your e-commerce success."""


# Convenience function for easy integration
async def process_unified_query(
    query: str,
    user_id: str,
    session_id: str,
    conversation_history: List[Dict[str, Any]] = None,
    metadata: Dict[str, Any] = None,
    preferences: Dict[str, Any] = None
) -> OrchestratorResponse:
    """
    Convenience function to process queries through the unified orchestrator
    
    Args:
        query: User query
        user_id: User identifier
        session_id: Session identifier
        conversation_history: Previous conversation messages
        metadata: Additional metadata
        preferences: User preferences
        
    Returns:
        Unified orchestrator response
    """
    orchestrator = UnifiedAgentOrchestrator()
    
    context = QueryContext(
        query=query,
        user_id=user_id,
        session_id=session_id,
        conversation_history=conversation_history or [],
        metadata=metadata or {},
        preferences=preferences or {}
    )
    
    return await orchestrator.process_query(context)
