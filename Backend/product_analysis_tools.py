import os
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)

class Platform(Enum):
    AMAZON = "amazon"
    TIKTOK_SHOP = "tiktok_shop"
    WALMART = "walmart"
    EBAY = "ebay"
    ETSY = "etsy"
    BESTBUY = "bestbuy"
    HOMEDEPOT = "homedepot"
    ZARA = "zara"
    GLOBAL = "global"

class AnalysisTool(Enum):
    BEST_SELLERS = "best_sellers"
    MARKET_GAP = "market_gap"
    TREND_FINDER = "trend_finder"
    COMPETITOR_ANALYSIS = "competitor_analysis"
    PRICE_OPTIMIZER = "price_optimizer"
    DEMAND_PREDICTOR = "demand_predictor"
    PROFIT_CALCULATOR = "profit_calculator"
    SEASONAL_ANALYSIS = "seasonal_analysis"

class ProductAnalysisTools:
    """Enhanced product analysis tools with platform and country support"""
    
    def __init__(self):
        self.supported_countries = self._get_supported_countries()
        self.tool_configs = self._initialize_tool_configs()
        
    def _get_supported_countries(self) -> Dict[str, List[str]]:
        """Get supported countries for each platform"""
        return {
            Platform.AMAZON.value: ["US", "UK", "CA", "DE", "FR", "IT", "ES", "JP", "AU", "IN", "MX", "BR"],
            Platform.TIKTOK_SHOP.value: ["US", "UK", "SG", "MY", "TH", "VN", "PH", "ID"],
            Platform.WALMART.value: ["US", "CA", "MX"],
            Platform.EBAY.value: ["US", "UK", "CA", "DE", "FR", "IT", "ES", "AU"],
            Platform.ETSY.value: ["US", "UK", "CA", "DE", "FR", "AU"],
            Platform.BESTBUY.value: ["US", "CA"],
            Platform.HOMEDEPOT.value: ["US", "CA", "MX"],
            Platform.ZARA.value: ["US", "UK", "ES", "FR", "DE", "IT", "CA", "AU", "JP"],
            Platform.GLOBAL.value: ["GLOBAL"]
        }
    
    def _initialize_tool_configs(self) -> Dict[str, Dict[str, Any]]:
        """Initialize comprehensive tool configurations"""
        return {
            AnalysisTool.BEST_SELLERS.value: {
                "name": "Best Sellers Analysis",
                "description": "Find top-selling products with high demand and profitability",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "category"],
                "optional_params": ["min_price", "max_price", "min_reviews", "max_competitors"],
                "output_format": {
                    "products": ["name", "price", "sales_volume", "reviews", "rating", "competitors", "profit_margin"],
                    "categories": ["name", "total_sales", "avg_price", "competition_level"],
                    "insights": ["trend_direction", "opportunity_score", "recommended_actions"]
                }
            },
            AnalysisTool.MARKET_GAP.value: {
                "name": "Market Gap Analysis",
                "description": "Identify products that are successful on one platform but missing on others",
                "platforms": [Platform.GLOBAL],
                "required_params": ["target_platform", "comparison_platforms", "country"],
                "optional_params": ["category", "price_range", "demand_threshold"],
                "output_format": {
                    "gaps": ["product_name", "source_platform", "target_platform", "opportunity_score", "estimated_demand"],
                    "cross_platform_analysis": ["platform_performance", "price_differences", "competition_gaps"],
                    "recommendations": ["action_type", "priority", "expected_roi", "implementation_steps"]
                }
            },
            AnalysisTool.TREND_FINDER.value: {
                "name": "Trend Analysis",
                "description": "Discover emerging trends and viral products across platforms",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "time_period"],
                "optional_params": ["category", "trend_type", "viral_threshold"],
                "output_format": {
                    "trends": ["trend_name", "growth_rate", "platforms_affected", "related_products"],
                    "viral_products": ["name", "growth_rate", "platforms", "viral_factors"],
                    "predictions": ["future_trends", "market_shifts", "opportunity_windows"]
                }
            },
            AnalysisTool.COMPETITOR_ANALYSIS.value: {
                "name": "Competitor Analysis",
                "description": "Analyze competitor strategies, pricing, and market positioning",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "product_category"],
                "optional_params": ["competitor_list", "analysis_depth", "price_comparison"],
                "output_format": {
                    "competitors": ["name", "market_share", "pricing_strategy", "strengths", "weaknesses"],
                    "market_positioning": ["price_segments", "quality_tiers", "brand_positioning"],
                    "opportunities": ["pricing_gaps", "feature_gaps", "service_gaps"]
                }
            },
            AnalysisTool.PRICE_OPTIMIZER.value: {
                "name": "Price Optimization",
                "description": "Find optimal pricing strategies based on market data and competition",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "product_type"],
                "optional_params": ["current_price", "cost_basis", "target_margin"],
                "output_format": {
                    "price_analysis": ["current_market_price", "competitor_prices", "price_elasticity"],
                    "recommendations": ["optimal_price", "price_range", "expected_volume", "profit_impact"],
                    "strategies": ["penetration_pricing", "premium_pricing", "competitive_pricing"]
                }
            },
            AnalysisTool.DEMAND_PREDICTOR.value: {
                "name": "Demand Prediction",
                "description": "Predict future demand patterns and seasonal variations",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "product_category"],
                "optional_params": ["historical_period", "seasonal_factors", "external_events"],
                "output_format": {
                    "demand_forecast": ["predicted_volume", "confidence_interval", "peak_periods"],
                    "seasonal_patterns": ["high_season", "low_season", "growth_periods"],
                    "factors": ["demand_drivers", "risk_factors", "market_influences"]
                }
            },
            AnalysisTool.PROFIT_CALCULATOR.value: {
                "name": "Profit Calculator",
                "description": "Calculate comprehensive profit margins including all costs and fees",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "product_price", "cost_basis"],
                "optional_params": ["shipping_cost", "marketing_cost", "storage_cost"],
                "output_format": {
                    "cost_breakdown": ["product_cost", "platform_fees", "shipping", "marketing", "other_costs"],
                    "profit_analysis": ["gross_profit", "net_profit", "profit_margin", "roi"],
                    "scenarios": ["best_case", "worst_case", "most_likely"]
                }
            },
            AnalysisTool.SEASONAL_ANALYSIS.value: {
                "name": "Seasonal Analysis",
                "description": "Analyze seasonal trends and identify seasonal opportunities",
                "platforms": list(Platform),
                "required_params": ["platform", "country", "product_category"],
                "optional_params": ["year_range", "seasonal_events", "geographic_factors"],
                "output_format": {
                    "seasonal_trends": ["peak_months", "low_months", "growth_patterns"],
                    "opportunities": ["seasonal_products", "timing_strategies", "inventory_planning"],
                    "calendar": ["key_dates", "promotional_periods", "preparation_timeline"]
                }
            }
        }
    
    def get_tool_config(self, tool: str) -> Dict[str, Any]:
        """Get configuration for a specific tool"""
        return self.tool_configs.get(tool, {})
    
    def get_supported_platforms(self, tool: str) -> List[str]:
        """Get supported platforms for a tool"""
        config = self.get_tool_config(tool)
        platforms = config.get("platforms", [])
        return [p.value if isinstance(p, Platform) else p for p in platforms]
    
    def get_supported_countries(self, platform: str) -> List[str]:
        """Get supported countries for a platform"""
        return self.supported_countries.get(platform, [])
    
    def validate_tool_params(self, tool: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Validate tool parameters"""
        config = self.get_tool_config(tool)
        if not config:
            return {"valid": False, "error": f"Tool '{tool}' not found"}
        
        required_params = config.get("required_params", [])
        missing_params = [p for p in required_params if p not in params or not params[p]]
        
        if missing_params:
            return {
                "valid": False, 
                "error": f"Missing required parameters: {', '.join(missing_params)}"
            }
        
        # Validate platform support
        platform = params.get("platform")
        if platform and platform not in self.get_supported_platforms(tool):
            return {
                "valid": False,
                "error": f"Platform '{platform}' not supported for tool '{tool}'"
            }
        
        # Validate country support
        country = params.get("country")
        if platform and country and country not in self.get_supported_countries(platform):
            return {
                "valid": False,
                "error": f"Country '{country}' not supported for platform '{platform}'"
            }
        
        return {"valid": True}
    
    def generate_analysis_prompt(self, tool: str, platform: str, country: str, params: Dict[str, Any]) -> str:
        """Generate specialized prompt for analysis tool"""
        config = self.get_tool_config(tool)
        tool_name = config.get("name", tool)
        description = config.get("description", "")
        
        base_prompt = f"""You are a specialized {tool_name} analyst for {platform} in {country}.
        
Task: {description}

Platform: {platform}
Country: {country}
Parameters: {json.dumps(params, indent=2)}

Instructions:
1. Use the appropriate web scraping tools for {platform}
2. Focus on {country}-specific data and market conditions
3. Apply local market knowledge including:
   - Currency and pricing norms
   - Cultural preferences
   - Seasonal patterns specific to {country}
   - Local competition landscape
   - Regulatory considerations
4. Provide actionable insights with specific recommendations
5. Include confidence levels and data quality indicators

"""
        
        # Add tool-specific instructions
        if tool == AnalysisTool.BEST_SELLERS.value:
            base_prompt += """
Best Sellers Analysis Focus:
- Identify products with high sales volume AND growth potential
- Calculate true profitability after all fees and costs
- Assess competition level and market saturation
- Find products with 3x+ markup potential
- Consider review velocity and rating trends
"""
        
        elif tool == AnalysisTool.MARKET_GAP.value:
            base_prompt += """
Market Gap Analysis Focus:
- Compare product availability across platforms
- Identify high-demand products missing on target platform
- Calculate opportunity scores based on demand vs. supply
- Assess cross-platform price differences
- Consider platform-specific requirements and restrictions
"""
        
        elif tool == AnalysisTool.TREND_FINDER.value:
            base_prompt += """
Trend Analysis Focus:
- Identify emerging trends before they peak
- Track viral products and their growth patterns
- Analyze social media influence on product demand
- Predict trend longevity and market impact
- Find early-stage opportunities with growth potential
"""
        
        output_format = config.get("output_format", {})
        if output_format:
            base_prompt += f"""
Required Output Format (JSON):
{json.dumps(output_format, indent=2)}

Ensure all data is accurate, recent, and includes confidence indicators.
"""
        
        return base_prompt
    
    def get_platform_specific_tools(self, platform: str) -> List[str]:
        """Get MCP tools specific to a platform"""
        platform_tools = {
            Platform.AMAZON.value: ["web_data_amazon_product_search"],
            Platform.TIKTOK_SHOP.value: ["web_data_tiktok_shop"],
            Platform.WALMART.value: ["web_data_walmart_product"],
            Platform.EBAY.value: ["web_data_ebay_product"],
            Platform.ETSY.value: ["web_data_etsy_products"],
            Platform.BESTBUY.value: ["web_data_bestbuy_products"],
            Platform.HOMEDEPOT.value: ["web_data_homedepot_products"],
            Platform.ZARA.value: ["web_data_zara_products"],
            Platform.GLOBAL.value: [
                "web_data_amazon_product_search", "web_data_tiktok_shop",
                "web_data_walmart_product", "web_data_ebay_product",
                "web_data_etsy_products", "web_data_bestbuy_products",
                "web_data_homedepot_products", "web_data_zara_products"
            ]
        }
        return platform_tools.get(platform, [])
    
    def create_analysis_config(self, tool: str, platform: str, country: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create complete analysis configuration"""
        validation = self.validate_tool_params(tool, {"platform": platform, "country": country, **params})
        
        if not validation["valid"]:
            return {"error": validation["error"]}
        
        prompt = self.generate_analysis_prompt(tool, platform, country, params)
        mcp_tools = self.get_platform_specific_tools(platform)
        
        return {
            "tool": tool,
            "platform": platform,
            "country": country,
            "parameters": params,
            "prompt": prompt,
            "mcp_tools": mcp_tools,
            "expected_output": self.get_tool_config(tool).get("output_format", {}),
            "created_at": datetime.now().isoformat()
        }
    
    def get_available_tools(self) -> List[Dict[str, Any]]:
        """Get list of all available analysis tools"""
        tools = []
        for tool_key, config in self.tool_configs.items():
            tools.append({
                "id": tool_key,
                "name": config["name"],
                "description": config["description"],
                "supported_platforms": self.get_supported_platforms(tool_key),
                "required_params": config["required_params"],
                "optional_params": config["optional_params"]
            })
        return tools
    
    def get_platform_country_matrix(self) -> Dict[str, List[str]]:
        """Get matrix of platforms and their supported countries"""
        return self.supported_countries.copy()
