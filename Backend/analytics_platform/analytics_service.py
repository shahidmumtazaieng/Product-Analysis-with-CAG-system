
```python
"""
Analytics Platform Service
Handles product analysis with demo tokens and user API management
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import asyncio

from .bright_data_mcp import BrightDataMCPClient
from .analytics_agents import AnalyticsAgentSystem
from ..api_key_management import APIKeyManager

logger = logging.getLogger(__name__)

@dataclass
class AnalysisConfig:
    """Analysis configuration"""
    tool: str
    platform: str  
    country: str
    parameters: Dict[str, Any]
    use_demo: bool
    user_id: str

class AnalyticsService:
    """Main analytics service for product research"""
    
    def __init__(self):
        """Initialize analytics service"""
        self.bright_data_client = None
        self.analytics_agent = AnalyticsAgentSystem()
        self.cache_storage = {}  # In production, use Redis
        
        # Company API keys for demo mode
        self.company_apis = {
            "anthropic_api_key": os.getenv("COMPANY_ANTHROPIC_API_KEY"),
            "bright_data_api_key": os.getenv("COMPANY_BRIGHT_DATA_API_KEY"),
            "openai_api_key": os.getenv("COMPANY_OPENAI_API_KEY")
        }
        
        logger.info("Analytics Service initialized")
    
    async def perform_analysis(
        self,
        tool: str,
        platform: str,
        country: str,
        parameters: Dict[str, Any],
        user_id: str,
        use_demo: bool = False
    ) -> Dict[str, Any]:
        """
        Perform comprehensive product analysis
        
        Args:
            tool: Analysis tool ("best_sellers", "market_gap", "trends")
            platform: Platform ("amazon", "tiktok_shop", "ebay", "walmart")
            country: Country code ("US", "UK", "CA")
            parameters: Additional parameters
            user_id: User identifier
            use_demo: Whether to use demo tokens
            
        Returns:
            Analysis results with data and UI configuration
        """
        try:
            analysis_id = f"analysis_{user_id}_{int(datetime.now().timestamp())}"
            
            logger.info(f"Starting analysis: {tool} on {platform} in {country} for user {user_id}")
            
            # Step 1: Get API keys (demo or user)
            api_keys = await self._get_api_keys(user_id, use_demo)
            
            # Step 2: Initialize Bright Data client
            self.bright_data_client = BrightDataMCPClient(api_keys["bright_data_api_key"])
            
            # Step 3: Scrape data based on tool and platform
            scraped_data = await self._scrape_platform_data(
                tool, platform, country, parameters
            )
            
            # Step 4: Analyze data with AI agents
            analysis_result = await self._analyze_scraped_data(
                tool, scraped_data, parameters, api_keys
            )
            
            # Step 5: Generate UI configuration
            ui_config = await self._generate_ui_config(tool, analysis_result)
            
            # Step 6: Cache data for conversational analysis
            await self._cache_analysis_data(user_id, {
                "analysis_id": analysis_id,
                "tool": tool,
                "platform": platform,
                "country": country,
                "scraped_data": scraped_data,
                "analysis_result": analysis_result,
                "timestamp": datetime.now().isoformat()
            })
            
            return {
                "analysis_id": analysis_id,
                "data": analysis_result["data"],
                "insights": analysis_result["insights"],
                "recommendations": analysis_result["recommendations"],
                "ui_config": ui_config,
                "metadata": {
                    "tool": tool,
                    "platform": platform,
                    "country": country,
                    "products_analyzed": len(scraped_data.get("products", [])),
                    "analysis_time": datetime.now().isoformat(),
                    "used_demo": use_demo
                }
            }
            
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            raise
    
    async def _get_api_keys(self, user_id: str, use_demo: bool) -> Dict[str, str]:
        """Get API keys (demo or user configured)"""
        if use_demo:
            return self.company_apis
        else:
            # Get user's configured API keys
            from ..user_management import user_manager
            user_apis = await user_manager.get_user_api_keys(user_id)
            
            if not user_apis:
                raise ValueError("User API keys not configured")
                
            return user_apis
    
    async def _scrape_platform_data(
        self,
        tool: str,
        platform: str,
        country: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Scrape data from specified platform"""
        try:
            if platform == "amazon":
                return await self._scrape_amazon_data(tool, country, parameters)
            elif platform == "tiktok_shop":
                return await self._scrape_tiktok_shop_data(tool, country, parameters)
            elif platform == "ebay":
                return await self._scrape_ebay_data(tool, country, parameters)
            elif platform == "walmart":
                return await self._scrape_walmart_data(tool, country, parameters)
            else:
                raise ValueError(f"Unsupported platform: {platform}")
                
        except Exception as e:
            logger.error(f"Scraping failed for {platform}: {str(e)}")
            # Return mock data for development
            return await self._get_mock_data(tool, platform, country)
    
    async def _scrape_amazon_data(self, tool: str, country: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Amazon data using Bright Data"""
        try:
            if tool == "best_sellers":
                query = parameters.get("query", "electronics")
                limit = parameters.get("limit", 50)
                
                return await self.bright_data_client.scrape_amazon_products(
                    query=query,
                    country=country,
                    limit=limit,
                    sort_by="best_sellers"
                )
            elif tool == "market_gap":
                return await self.bright_data_client.scrape_amazon_categories(
                    country=country,
                    analyze_gaps=True
                )
            elif tool == "trends":
                return await self.bright_data_client.scrape_amazon_trending(
                    country=country,
                    time_period="30_days"
                )
            else:
                raise ValueError(f"Unsupported tool for Amazon: {tool}")
                
        except Exception as e:
            logger.error(f"Amazon scraping failed: {str(e)}")
            return await self._get_mock_data(tool, "amazon", country)
    
    async def _scrape_tiktok_shop_data(self, tool: str, country: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape TikTok Shop data"""
        try:
            if tool == "best_sellers":
                return await self.bright_data_client.scrape_tiktok_shop_products(
                    country=country,
                    category=parameters.get("category", "all"),
                    sort_by="sales"
                )
            elif tool == "trends":
                return await self.bright_data_client.scrape_tiktok_trending_products(
                    country=country,
                    time_period="7_days"
                )
            else:
                raise ValueError(f"Unsupported tool for TikTok Shop: {tool}")
                
        except Exception as e:
            logger.error(f"TikTok Shop scraping failed: {str(e)}")
            return await self._get_mock_data(tool, "tiktok_shop", country)
    
    async def _scrape_ebay_data(self, tool: str, country: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape eBay data"""
        try:
            return await self.bright_data_client.scrape_ebay_products(
                query=parameters.get("query", "electronics"),
                country=country,
                condition=parameters.get("condition", "all")
            )
        except Exception as e:
            logger.error(f"eBay scraping failed: {str(e)}")
            return await self._get_mock_data(tool, "ebay", country)
    
    async def _scrape_walmart_data(self, tool: str, country: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Scrape Walmart data"""
        try:
            return await self.bright_data_client.scrape_walmart_products(
                query=parameters.get("query", "home"),
                country=country,
                sort_by="best_match"
            )
        except Exception as e:
            logger.error(f"Walmart scraping failed: {str(e)}")
            return await self._get_mock_data(tool, "walmart", country)
    
    async def _get_mock_data(self, tool: str, platform: str, country: str) -> Dict[str, Any]:
        """Generate mock data for development/testing"""
        mock_products = []
        
        for i in range(20):
            mock_products.append({
                "id": f"product_{i}",
                "title": f"Sample Product {i} from {platform}",
                "price": 25.99 + (i * 5),
                "rating": 4.0 + (i % 5) * 0.2,
                "reviews_count": 100 + (i * 50),
                "sales_rank": i + 1,
                "category": "Electronics",
                "image_url": f"https://example.com/product_{i}.jpg",
                "seller": f"Seller_{i}",
                "availability": "In Stock",
                "platform": platform,
                "country": country
            })
        
        return {
            "products": mock_products,
            "total_found": len(mock_products),
            "search_time": 1.5,
            "platform": platform,
            "country": country,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _analyze_scraped_data(
        self,
        tool: str,
        scraped_data: Dict[str, Any],
        parameters: Dict[str, Any],
        api_keys: Dict[str, str]
    ) -> Dict[str, Any]:
        """Analyze scraped data using AI agents"""
        try:
            # Use analytics agent system for analysis
            from .analytics_agents import AnalysisRequest, AnalysisType
            from .bright_data_mcp import ScrapingResponse
            
            # Convert tool name to AnalysisType
            analysis_type_map = {
                "best_sellers": AnalysisType.BEST_SELLERS,
                "market_gap": AnalysisType.GAP_ANALYSIS,
                "trends": AnalysisType.TREND_ANALYSIS,
                "competitor_analysis": AnalysisType.COMPETITOR_ANALYSIS
            }
            
            analysis_type = analysis_type_map.get(tool, AnalysisType.BEST_SELLERS)
            
            # Create scraping response object
            scraping_response = ScrapingResponse(
                products=scraped_data.get("products", []),
                total_found=scraped_data.get("total_found", 0),
                search_time=scraped_data.get("search_time", 0),
                platform=scraped_data.get("platform"),
                timestamp=scraped_data.get("timestamp")
            )
            
            # Create analysis request
            analysis_request = AnalysisRequest(
                analysis_type=analysis_type,
                data=scraping_response,
                parameters=parameters
            )
            
            # Perform analysis
            analysis_result = await self.analytics_agent.analyze(analysis_request)
            
            return {
                "data": analysis_result.csv_data,
                "insights": analysis_result.insights,
                "recommendations": analysis_result.recommendations,
                "metrics": analysis_result.metrics,
                "ui_sections": [section.__dict__ for section in analysis_result.ui_sections],
                "confidence": analysis_result.confidence_score
            }
            
        except Exception as e:
            logger.error(f"Data analysis failed: {str(e)}")
            # Return basic analysis
            return {
                "data": scraped_data.get("products", []),
                "insights": [f"Found {len(scraped_data.get('products', []))} products"],
                "recommendations": ["Analyze the data for trends and opportunities"],
                "metrics": {"total_products": len(scraped_data.get("products", []))},
                "ui_sections": [],
                "confidence": 0.7
            }
    
    async def _generate_ui_config(self, tool: str, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """Generate UI configuration for frontend display"""
        ui_sections = analysis_result.get("ui_sections", [])
        
        return {
            "layout": "grid",
            "sections": ui_sections,
            "table_config": {
                "columns": [
                    {"key": "title", "label": "Product", "sortable": True},
                    {"key": "price", "label": "Price", "sortable": True, "type": "currency"},
                    {"key": "rating", "label": "Rating", "sortable": True, "type": "rating"},
                    {"key": "reviews_count", "label": "Reviews", "sortable": True, "type": "number"},
                    {"key": "sales_rank", "label": "Rank", "sortable": True, "type": "number"}
                ],
                "default_sort": {"key": "sales_rank", "direction": "asc"},
                "filters": [
                    {"key": "price", "type": "range", "min": 0, "max": 1000},
                    {"key": "rating", "type": "range", "min": 1, "max": 5},
                    {"key": "category", "type": "select", "options": []}
                ]
            },
            "export_options": ["csv", "json", "excel"],
            "visualization": {
                "charts": [
                    {"type": "price_distribution", "title": "Price Distribution"},
                    {"type": "rating_analysis", "title": "Rating Analysis"},
                    {"type": "category_breakdown", "title": "Category Breakdown"}
                ]
            }
        }
    
    async def _cache_analysis_data(self, user_id: str, analysis_data: Dict[str, Any]):
        """Cache analysis data for conversational analysis"""
        cache_key = f"analysis_data_{user_id}"
        self.cache_storage[cache_key] = analysis_data
        logger.info(f"Cached analysis data for user: {user_id}")
    
    async def get_cached_analysis_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get cached analysis data for user"""
        cache_key = f"analysis_data_{user_id}"
        return self.cache_storage.get(cache_key)
    
    async def chat_with_data(
        self,
        message: str,
        cached_data: Dict[str, Any],
        user_id: str,
        use_demo: bool = False
    ) -> Dict[str, Any]:
        """Chat with cached analysis data (CAG - Cached Augmented Generation)"""
        try:
            # Get API keys
            api_keys = await self._get_api_keys(user_id, use_demo)
            
            # Prepare context from cached data
            products = cached_data.get("scraped_data", {}).get("products", [])
            analysis_result = cached_data.get("analysis_result", {})
            
            context = f"""
            You are analyzing {len(products)} products from {cached_data.get('platform')} in {cached_data.get('country')}.
            
            Analysis Type: {cached_data.get('tool')}
            
            Key Insights: {', '.join(analysis_result.get('insights', []))}
            
            Available Data: Product titles, prices, ratings, reviews, categories, sales ranks
            
            User Question: {message}
            
            Provide a helpful response based on the cached data analysis.
            """
            
            # Use appropriate LLM API
            if use_demo and self.company_apis.get("anthropic_api_key"):
                # Use company Anthropic API
                response = await self._chat_with_anthropic(context, self.company_apis["anthropic_api_key"])
            elif api_keys.get("anthropic_api_key"):
                # Use user's Anthropic API
                response = await self._chat_with_anthropic(context, api_keys["anthropic_api_key"])
            else:
                response = "I need API configuration to analyze your data. Please configure your APIs or use demo mode."
            
            return {
                "response": response,
                "data_insights": analysis_result.get("insights", []),
                "suggestions": [
                    "What are the top 5 products by price?",
                    "Which category has the highest ratings?",
                    "Show me products under $50",
                    "What's the average price range?"
                ]
            }
            
        except Exception as e:
            logger.error(f"Chat with data failed: {str(e)}")
            return {
                "response": "I encountered an error analyzing your data. Please try again.",
                "data_insights": [],
                "suggestions": []
            }
    
    async def _chat_with_anthropic(self, context: str, api_key: str) -> str:
        """Chat using Anthropic Claude API"""
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=api_key)
            response = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                messages=[{"role": "user", "content": context}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic chat failed: {str(e)}")
            return "I encountered an error processing your question. Please try again."
    
    async def get_user_usage_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user usage statistics"""
        # In production, fetch from database
        return {
            "analyses_performed": 5,
            "demo_tokens_used": 3,
            "demo_tokens_remaining": 47,
            "last_analysis": "2024-01-15T10:30:00Z",
            "favorite_tools": ["best_sellers", "market_gap"],
            "favorite_platforms": ["amazon", "tiktok_shop"]
        }
```
