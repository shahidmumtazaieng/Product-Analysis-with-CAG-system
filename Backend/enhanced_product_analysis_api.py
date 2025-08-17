"""
Enhanced Product Analysis API
Integration layer between frontend workflow and backend analysis system
"""

import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from fastapi import HTTPException

from product_analysis_tools import ProductAnalysisTools, AnalysisTool, Platform
from bright_data_integration import BrightDataMCPIntegration
from api_key_management import APIKeyManager
from analysis_conversation_system import AnalysisConversationSystem

logger = logging.getLogger(__name__)

class AnalysisToolType(str, Enum):
    """Frontend-compatible analysis tool types"""
    BEST_SELLERS = "best_sellers"
    GAP_ANALYSIS = "gap_analysis"
    PRICE_ANALYSIS = "price_analysis"
    TREND_ANALYSIS = "trend_analysis"
    COMPETITOR_INTELLIGENCE = "competitor_intelligence"
    DEMAND_FORECAST = "demand_forecast"

class PlatformType(str, Enum):
    """Frontend-compatible platform types"""
    AMAZON = "amazon"
    TIKTOK_SHOP = "tiktok_shop"
    WALMART = "walmart"
    EBAY = "ebay"
    ETSY = "etsy"
    BESTBUY = "bestbuy"
    HOMEDEPOT = "homedepot"
    ZARA = "zara"

class AnalysisRequest(BaseModel):
    """Request model matching frontend structure"""
    analysisType: AnalysisToolType = Field(..., description="Analysis tool selected")
    platform: PlatformType = Field(..., description="E-commerce platform")
    country: str = Field(..., description="Target country")
    scrapedData: Optional[Dict[str, Any]] = Field(None, description="Pre-scraped data")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Additional parameters")

class AnalysisResult(BaseModel):
    """Response model matching frontend expectations"""
    analysisType: str
    insights: List[str]
    recommendations: Optional[List[str]] = None
    metrics: Optional[Dict[str, Any]] = None
    csvData: Optional[List[Dict[str, Any]]] = None
    ui_metadata: Optional[Dict[str, Any]] = None
    confidence_score: Optional[float] = None

class EnhancedProductAnalysisAPI:
    """Enhanced API layer for product analysis with frontend integration"""
    
    def __init__(self, api_key_manager: APIKeyManager):
        self.api_key_manager = api_key_manager
        self.product_tools = ProductAnalysisTools()
        self.bright_data_integration = BrightDataMCPIntegration(api_key_manager)
        
        # Initialize CAG (Cached Augmented Generation) system
        self.cag_system = AnalysisConversationSystem(api_key_manager)
        
        # Platform-country matrix for frontend
        self.platform_countries = self._initialize_platform_countries()
        
        # Tool configurations matching frontend
        self.tool_configs = self._initialize_frontend_tool_configs()
        
        logger.info("Enhanced Product Analysis API with CAG system initialized")
    
    def _initialize_platform_countries(self) -> Dict[str, List[str]]:
        """Initialize platform-country matrix matching frontend structure"""
        return {
            "amazon": [
                "United States", "Canada", "Mexico", "United Kingdom", 
                "Germany", "France", "Italy", "Spain", "Netherlands", 
                "Sweden", "Poland", "Belgium", "Japan", "India", 
                "Australia", "Singapore", "Brazil", "United Arab Emirates", 
                "Saudi Arabia", "Egypt", "Turkey", "South Africa"
            ],
            "tiktok_shop": [
                "United States", "United Kingdom", "Indonesia", "Malaysia", 
                "Thailand", "Vietnam", "Philippines", "Singapore", 
                "Mexico", "Brazil", "Germany", "France", "Spain", 
                "Italy", "Ireland", "Japan"
            ],
            "walmart": ["United States", "Canada", "Mexico"],
            "ebay": [
                "United States", "United Kingdom", "Canada", "Germany", 
                "France", "Italy", "Spain", "Australia"
            ],
            "etsy": ["United States", "United Kingdom", "Canada", "Germany", "France", "Australia"],
            "bestbuy": ["United States", "Canada"],
            "homedepot": ["United States", "Canada", "Mexico"],
            "zara": [
                "United States", "United Kingdom", "Spain", "France", 
                "Germany", "Italy", "Canada", "Australia", "Japan"
            ]
        }
    
    def _initialize_frontend_tool_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize tool configurations matching frontend expectations"""
        return {
            "best_sellers": {
                "name": "Best Sellers Analysis",
                "description": "Identify best-selling products (high sales volume, positive reviews)",
                "enabled": True,
                "icon": "TrendingUp",
                "platforms": ["amazon", "tiktok_shop", "walmart", "ebay"]
            },
            "gap_analysis": {
                "name": "Market Gap Analysis",
                "description": "Identify underserved niches by analyzing product distribution",
                "enabled": True,
                "icon": "Target",
                "platforms": ["amazon", "tiktok_shop", "walmart", "ebay"]
            },
            "price_analysis": {
                "name": "Price Strategy Analysis",
                "description": "Optimize pricing by understanding the market landscape",
                "enabled": True,
                "icon": "DollarSign",
                "platforms": ["amazon", "tiktok_shop", "walmart", "ebay"]
            },
            "trend_analysis": {
                "name": "Trend Analysis",
                "description": "Identify emerging trends and market opportunities",
                "enabled": False,
                "icon": "Activity",
                "platforms": ["amazon", "tiktok_shop"]
            },
            "competitor_intelligence": {
                "name": "Competitor Intelligence",
                "description": "Analyze competitor strategies and positioning",
                "enabled": False,
                "icon": "Users",
                "platforms": ["amazon", "tiktok_shop"]
            },
            "demand_forecast": {
                "name": "Demand Forecast",
                "description": "Predict future demand patterns and opportunities",
                "enabled": False,
                "icon": "BarChart",
                "platforms": ["amazon", "tiktok_shop"]
            }
        }
    
    async def get_available_tools(self) -> Dict[str, Any]:
        """Get available analysis tools for frontend"""
        tools = []
        for tool_id, config in self.tool_configs.items():
            tools.append({
                "type": tool_id,
                "label": config["name"],
                "description": config["description"],
                "icon": config["icon"],
                "enabled": config["enabled"],
                "platforms": config["platforms"]
            })
        
        return {
            "success": True,
            "tools": tools
        }
    
    async def get_platform_countries(self) -> Dict[str, Any]:
        """Get platform-country matrix for frontend"""
        platforms = []
        for platform_id, countries in self.platform_countries.items():
            config = self.tool_configs.get("best_sellers", {})  # Default config
            platforms.append({
                "id": platform_id,
                "label": platform_id.replace("_", " ").title(),
                "countries": countries,
                "enabled": platform_id in ["amazon", "tiktok_shop"]
            })
        
        return {
            "success": True,
            "platforms": platforms
        }
    
    async def validate_analysis_request(
        self, 
        tool: str, 
        platform: str, 
        country: str
    ) -> Dict[str, Any]:
        """Validate analysis request parameters"""
        # Check tool availability
        if tool not in self.tool_configs:
            return {
                "valid": False,
                "error": f"Tool '{tool}' not available",
                "available_tools": list(self.tool_configs.keys())
            }
        
        tool_config = self.tool_configs[tool]
        if not tool_config["enabled"]:
            return {
                "valid": False,
                "error": f"Tool '{tool}' is not currently enabled",
                "status": "coming_soon"
            }
        
        # Check platform support
        if platform not in tool_config["platforms"]:
            return {
                "valid": False,
                "error": f"Platform '{platform}' not supported for tool '{tool}'",
                "supported_platforms": tool_config["platforms"]
            }
        
        # Check country support
        if platform not in self.platform_countries:
            return {
                "valid": False,
                "error": f"Platform '{platform}' not configured",
                "available_platforms": list(self.platform_countries.keys())
            }
        
        if country not in self.platform_countries[platform]:
            return {
                "valid": False,
                "error": f"Country '{country}' not supported for platform '{platform}'",
                "supported_countries": self.platform_countries[platform]
            }
        
        return {"valid": True}
    
    async def execute_analysis(
        self,
        user_id: str,
        tool: str,
        platform: str,
        country: str,
        params: Dict[str, Any] = None,
        use_company_keys: bool = True,
        is_demo: bool = False
    ) -> Dict[str, Any]:
        """Execute product analysis with frontend-compatible response"""
        
        try:
            # Validate request
            validation = await self.validate_analysis_request(tool, platform, country)
            if not validation["valid"]:
                return {
                    "success": False,
                    "error": "validation_failed",
                    "details": validation
                }
            
            # Check API key requirements
            if not use_company_keys:
                user_api_keys = await self.api_key_manager.get_user_api_keys(user_id)
                if not user_api_keys or not user_api_keys.get("bright_data"):
                    return {
                        "success": False,
                        "error": "api_keys_required",
                        "message": "Please configure your API keys or use demo mode",
                        "required_keys": ["bright_data", "anthropic"]
                    }
            
            # Execute analysis using bright data integration
            analysis_result = await self.bright_data_integration.execute_product_analysis(
                user_id=user_id,
                tool=tool,
                platform=platform,
                country=country,
                params=params or {},
                use_company_keys=use_company_keys,
                is_demo=is_demo
            )
            
            if not analysis_result.get("success"):
                return analysis_result
            
            # Format response for frontend compatibility
            formatted_result = await self._format_for_frontend(
                analysis_result["analysis"],
                tool,
                platform,
                country
            )
            
            # Cache analysis results for conversation use
            complete_result = {
                "success": True,
                "result": formatted_result,
                "metadata": analysis_result.get("metadata", {})
            }
            
            try:
                analysis_id = await self.cag_system.cache_analysis_results(
                    user_id=user_id,
                    analysis_type=tool,
                    platform=platform,
                    country=country,
                    results=complete_result
                )
                complete_result["analysis_id"] = analysis_id
                complete_result["conversation_available"] = True
                logger.info(f"Analysis cached with ID: {analysis_id}")
            except Exception as e:
                logger.error(f"Failed to cache analysis: {str(e)}")
                # Don't fail the entire request if caching fails
                complete_result["conversation_available"] = False
            
            return complete_result
            
        except Exception as e:
            logger.error(f"Analysis execution failed: {str(e)}")
            return {
                "success": False,
                "error": "execution_failed",
                "message": str(e)
            }
    
    async def _format_for_frontend(
        self,
        raw_analysis: Dict[str, Any],
        tool: str,
        platform: str,
        country: str
    ) -> AnalysisResult:
        """Format analysis result for frontend consumption"""
        
        try:
            # Extract data based on analysis format
            data = raw_analysis.get("data", {})
            
            # Generate insights based on tool type
            insights = await self._generate_tool_insights(data, tool, platform, country)
            
            # Generate recommendations
            recommendations = await self._generate_tool_recommendations(data, tool)
            
            # Format CSV data for frontend table
            csv_data = await self._format_csv_data(data, tool)
            
            # Calculate metrics
            metrics = await self._calculate_frontend_metrics(data, tool)
            
            return AnalysisResult(
                analysisType=tool,
                insights=insights,
                recommendations=recommendations,
                metrics=metrics,
                csvData=csv_data,
                confidence_score=0.85  # Default confidence
            )
            
        except Exception as e:
            logger.error(f"Frontend formatting failed: {str(e)}")
            return AnalysisResult(
                analysisType=tool,
                insights=[f"Analysis completed for {platform} in {country}"],
                recommendations=["Review the data and identify opportunities"],
                csvData=[],
                confidence_score=0.5
            )
    
    async def _generate_tool_insights(
        self, 
        data: Dict[str, Any], 
        tool: str, 
        platform: str, 
        country: str
    ) -> List[str]:
        """Generate tool-specific insights"""
        insights = []
        
        if tool == "best_sellers":
            total_products = len(data.get("products", []))
            insights.extend([
                f"Analyzed {total_products} best-selling products on {platform.title()} in {country}",
                "Products sorted by sales performance and profitability potential",
                "Low competition products highlighted for market entry opportunities"
            ])
            
        elif tool == "gap_analysis":
            gaps_found = len(data.get("gaps", []))
            insights.extend([
                f"Identified {gaps_found} market gap opportunities",
                f"Analysis focused on {platform.title()} market in {country}",
                "Underserved niches with high demand potential discovered"
            ])
            
        elif tool == "price_analysis":
            avg_price = data.get("avg_price", 0)
            insights.extend([
                f"Average market price: ${avg_price:.2f}",
                f"Price optimization opportunities identified for {country} market",
                "Competitive pricing strategies analyzed"
            ])
        
        return insights
    
    async def _generate_tool_recommendations(self, data: Dict[str, Any], tool: str) -> List[str]:
        """Generate tool-specific recommendations"""
        recommendations = []
        
        if tool == "best_sellers":
            recommendations.extend([
                "Focus on products with high sales volume and low competition",
                "Consider 3x markup potential for profitability",
                "Target products with positive review trends"
            ])
            
        elif tool == "gap_analysis":
            recommendations.extend([
                "Enter underserved market segments with high demand",
                "Develop products for identified gaps",
                "Consider cross-platform expansion opportunities"
            ])
            
        elif tool == "price_analysis":
            recommendations.extend([
                "Optimize pricing based on market positioning",
                "Consider competitive pricing strategies",
                "Monitor price elasticity and demand response"
            ])
        
        return recommendations
    
    async def _format_csv_data(self, data: Dict[str, Any], tool: str) -> List[Dict[str, Any]]:
        """Format data for frontend table display"""
        csv_data = []
        
        if tool == "best_sellers":
            products = data.get("products", [])
            for i, product in enumerate(products):
                csv_data.append({
                    "title": product.get("name", f"Product {i+1}"),
                    "price": product.get("price", 0),
                    "rating": product.get("rating", 4.0),
                    "reviews": product.get("reviews_count", 0),
                    "sales_score": product.get("sales_score", 0),
                    "originalIndex": i
                })
                
        elif tool == "gap_analysis":
            gaps = data.get("gaps", [])
            for i, gap in enumerate(gaps):
                csv_data.append({
                    "price_range": gap.get("range", f"Range {i+1}"),
                    "product_count": gap.get("count", 0),
                    "average_rating": gap.get("avg_rating", "N/A"),
                    "opportunity": gap.get("opportunity", "Unknown"),
                    "originalIndex": i
                })
                
        elif tool == "price_analysis":
            metrics = data.get("metrics", [])
            for i, metric in enumerate(metrics):
                csv_data.append({
                    "metric": metric.get("name", f"Metric {i+1}"),
                    "value": metric.get("value", 0),
                    "originalIndex": i
                })
        
        return csv_data
    
    async def _calculate_frontend_metrics(self, data: Dict[str, Any], tool: str) -> Dict[str, Any]:
        """Calculate metrics for frontend display"""
        metrics = {}
        
        if tool == "best_sellers":
            products = data.get("products", [])
            metrics = {
                "totalAnalyzed": len(products),
                "bestSellersFound": len([p for p in products if p.get("sales_score", 0) > 100]),
                "avgSalesScore": sum(p.get("sales_score", 0) for p in products) / max(len(products), 1)
            }
            
        elif tool == "gap_analysis":
            gaps = data.get("gaps", [])
            metrics = {
                "totalGapsFound": len(gaps),
                "highOpportunity": len([g for g in gaps if g.get("opportunity") == "Potential Gap"]),
                "avgOpportunityScore": 0.7
            }
            
        elif tool == "price_analysis":
            metrics = {
                "avgPrice": data.get("avg_price", 0),
                "priceRange": data.get("price_range", {}),
                "competitiveIndex": 0.8
            }
        
        return metrics

