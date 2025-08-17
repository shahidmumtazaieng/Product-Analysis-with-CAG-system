import os
import json
import logging
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
import pandas as pd

logger = logging.getLogger(__name__)

@dataclass
class ProductData:
    """Standard product data structure"""
    name: str
    price: float
    currency: str
    rating: float
    reviews_count: int
    sales_rank: Optional[int] = None
    availability: str = "unknown"
    seller: str = "unknown"
    category: str = "unknown"
    image_url: Optional[str] = None
    product_url: Optional[str] = None
    description: Optional[str] = None
    features: List[str] = None
    shipping_info: Dict[str, Any] = None
    profit_margin: Optional[float] = None
    competition_score: Optional[float] = None
    opportunity_score: Optional[float] = None
    
    def __post_init__(self):
        if self.features is None:
            self.features = []
        if self.shipping_info is None:
            self.shipping_info = {}

@dataclass
class AnalysisMetrics:
    """Analysis metrics for products"""
    total_products: int
    avg_price: float
    avg_rating: float
    total_reviews: int
    categories_covered: int
    competition_level: str
    market_saturation: float
    trending_score: float
    seasonal_factor: float

class BaseScrapingAgent(ABC):
    """Base class for specialized scraping agents"""
    
    def __init__(self, platform: str):
        self.platform = platform
        self.scraped_data = []
        self.analysis_metrics = None
        
    @abstractmethod
    async def scrape_products(self, search_params: Dict[str, Any]) -> List[ProductData]:
        """Scrape products from the platform"""
        pass
    
    @abstractmethod
    def format_for_ui(self, products: List[ProductData]) -> Dict[str, Any]:
        """Format scraped data for UI display"""
        pass
    
    def calculate_metrics(self, products: List[ProductData]) -> AnalysisMetrics:
        """Calculate analysis metrics"""
        if not products:
            return AnalysisMetrics(0, 0, 0, 0, 0, "unknown", 0, 0, 0)
        
        total_products = len(products)
        avg_price = sum(p.price for p in products) / total_products
        avg_rating = sum(p.rating for p in products if p.rating > 0) / len([p for p in products if p.rating > 0]) if any(p.rating > 0 for p in products) else 0
        total_reviews = sum(p.reviews_count for p in products)
        categories = set(p.category for p in products if p.category != "unknown")
        
        # Calculate competition level based on review counts
        high_competition_products = [p for p in products if p.reviews_count > 1000]
        competition_level = "high" if len(high_competition_products) > total_products * 0.6 else "medium" if len(high_competition_products) > total_products * 0.3 else "low"
        
        # Calculate market saturation
        market_saturation = min(len(high_competition_products) / max(total_products, 1), 1.0)
        
        # Calculate trending score (based on reviews velocity - simplified)
        trending_score = min(total_reviews / max(total_products * 100, 1), 1.0)
        
        return AnalysisMetrics(
            total_products=total_products,
            avg_price=avg_price,
            avg_rating=avg_rating,
            total_reviews=total_reviews,
            categories_covered=len(categories),
            competition_level=competition_level,
            market_saturation=market_saturation,
            trending_score=trending_score,
            seasonal_factor=0.5  # Placeholder
        )

class AmazonBestSellersAgent(BaseScrapingAgent):
    """Specialized agent for Amazon best sellers with advanced analysis"""
    
    def __init__(self):
        super().__init__("amazon")
        self.amazon_fee_structure = {
            "referral_fee": 0.15,  # 15% average
            "fulfillment_fee": 0.20,  # ~$2-5 per item
            "storage_fee": 0.05,   # 5% of product cost
            "advertising_cost": 0.10  # 10% of sales for PPC
        }
    
    async def scrape_products(self, search_params: Dict[str, Any]) -> List[ProductData]:
        """Scrape Amazon best sellers with profit calculation"""
        try:
            # This would integrate with the MCP Amazon tool
            # For now, returning mock data structure
            category = search_params.get("category", "Electronics")
            country = search_params.get("country", "US")
            max_products = search_params.get("limit", 50)
            
            logger.info(f"Scraping Amazon best sellers for {category} in {country}")
            
            # Mock data - replace with actual MCP integration
            products = []
            
            # In real implementation, this would call:
            # mcp_result = await mcp_client.call_tool("web_data_amazon_product_search", search_params)
            
            return products
            
        except Exception as e:
            logger.error(f"Amazon scraping failed: {str(e)}")
            return []
    
    def calculate_amazon_profit(self, product: ProductData, cost_price: float) -> Dict[str, float]:
        """Calculate Amazon-specific profit margins"""
        selling_price = product.price
        
        # Calculate all Amazon fees
        referral_fee = selling_price * self.amazon_fee_structure["referral_fee"]
        fulfillment_fee = max(2.0, selling_price * 0.1)  # Minimum $2 or 10%
        storage_fee = cost_price * self.amazon_fee_structure["storage_fee"]
        advertising_cost = selling_price * self.amazon_fee_structure["advertising_cost"]
        
        total_fees = referral_fee + fulfillment_fee + storage_fee + advertising_cost
        net_revenue = selling_price - total_fees
        profit = net_revenue - cost_price
        profit_margin = (profit / selling_price) * 100 if selling_price > 0 else 0
        
        return {
            "selling_price": selling_price,
            "cost_price": cost_price,
            "referral_fee": referral_fee,
            "fulfillment_fee": fulfillment_fee,
            "storage_fee": storage_fee,
            "advertising_cost": advertising_cost,
            "total_fees": total_fees,
            "net_revenue": net_revenue,
            "profit": profit,
            "profit_margin": profit_margin,
            "roi": (profit / cost_price) * 100 if cost_price > 0 else 0
        }
    
    def format_for_ui(self, products: List[ProductData]) -> Dict[str, Any]:
        """Format Amazon data for UI with profit analysis"""
        if not products:
            return {"error": "No products found"}
        
        # Create table data
        table_data = []
        for product in products:
            profit_calc = self.calculate_amazon_profit(product, product.price * 0.3)  # Assume 30% cost
            
            table_data.append({
                "name": product.name,
                "price": f"${product.price:.2f}",
                "rating": f"{product.rating}/5 ⭐",
                "reviews": f"{product.reviews_count:,}",
                "profit_margin": f"{profit_calc['profit_margin']:.1f}%",
                "estimated_profit": f"${profit_calc['profit']:.2f}",
                "competition": self._assess_competition(product),
                "opportunity": self._calculate_opportunity_score(product),
                "category": product.category,
                "seller": product.seller
            })
        
        # Calculate metrics
        metrics = self.calculate_metrics(products)
        
        # Create charts data
        charts_data = {
            "price_distribution": self._create_price_distribution(products),
            "category_breakdown": self._create_category_breakdown(products),
            "profit_vs_competition": self._create_profit_competition_chart(products),
            "rating_analysis": self._create_rating_analysis(products)
        }
        
        return {
            "platform": "Amazon",
            "summary": {
                "total_products": len(products),
                "avg_price": f"${metrics.avg_price:.2f}",
                "avg_rating": f"{metrics.avg_rating:.1f}/5",
                "total_reviews": f"{metrics.total_reviews:,}",
                "competition_level": metrics.competition_level,
                "categories": metrics.categories_covered
            },
            "table": {
                "headers": [
                    "Product Name", "Price", "Rating", "Reviews", 
                    "Profit Margin", "Est. Profit", "Competition", 
                    "Opportunity", "Category", "Seller"
                ],
                "data": table_data,
                "sortable_columns": ["price", "rating", "reviews", "profit_margin", "opportunity"],
                "filterable_columns": ["category", "seller", "competition"]
            },
            "charts": charts_data,
            "insights": self._generate_insights(products, metrics),
            "recommendations": self._generate_recommendations(products),
            "export_options": ["csv", "excel", "json"]
        }
    
    def _assess_competition(self, product: ProductData) -> str:
        """Assess competition level for a product"""
        if product.reviews_count > 2000:
            return "High"
        elif product.reviews_count > 500:
            return "Medium"
        else:
            return "Low"
    
    def _calculate_opportunity_score(self, product: ProductData) -> int:
        """Calculate opportunity score (1-10)"""
        score = 5  # Base score
        
        # Adjust based on reviews (less competition = higher score)
        if product.reviews_count < 100:
            score += 3
        elif product.reviews_count < 500:
            score += 1
        elif product.reviews_count > 2000:
            score -= 2
        
        # Adjust based on rating
        if product.rating > 4.5:
            score += 1
        elif product.rating < 3.5:
            score -= 1
        
        # Adjust based on price range (sweet spot analysis)
        if 20 <= product.price <= 100:
            score += 2
        elif product.price > 200:
            score -= 1
        
        return max(1, min(10, score))
    
    def _create_price_distribution(self, products: List[ProductData]) -> Dict[str, Any]:
        """Create price distribution chart data"""
        price_ranges = {
            "$0-$25": 0, "$25-$50": 0, "$50-$100": 0, 
            "$100-$200": 0, "$200+": 0
        }
        
        for product in products:
            if product.price <= 25:
                price_ranges["$0-$25"] += 1
            elif product.price <= 50:
                price_ranges["$25-$50"] += 1
            elif product.price <= 100:
                price_ranges["$50-$100"] += 1
            elif product.price <= 200:
                price_ranges["$100-$200"] += 1
            else:
                price_ranges["$200+"] += 1
        
        return {
            "type": "bar",
            "title": "Price Distribution",
            "labels": list(price_ranges.keys()),
            "data": list(price_ranges.values()),
            "colors": ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
        }
    
    def _create_category_breakdown(self, products: List[ProductData]) -> Dict[str, Any]:
        """Create category breakdown chart"""
        categories = {}
        for product in products:
            categories[product.category] = categories.get(product.category, 0) + 1
        
        return {
            "type": "pie",
            "title": "Category Breakdown",
            "labels": list(categories.keys()),
            "data": list(categories.values()),
            "colors": ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", "#DDA0DD"]
        }
    
    def _create_profit_competition_chart(self, products: List[ProductData]) -> Dict[str, Any]:
        """Create profit vs competition scatter plot"""
        data_points = []
        for product in products:
            profit_calc = self.calculate_amazon_profit(product, product.price * 0.3)
            data_points.append({
                "x": product.reviews_count,  # Competition indicator
                "y": profit_calc["profit_margin"],  # Profit
                "label": product.name[:20] + "..." if len(product.name) > 20 else product.name,
                "size": product.rating * 2  # Bubble size based on rating
            })
        
        return {
            "type": "scatter",
            "title": "Profit Margin vs Competition",
            "xAxis": "Number of Reviews (Competition)",
            "yAxis": "Profit Margin (%)",
            "data": data_points
        }
    
    def _create_rating_analysis(self, products: List[ProductData]) -> Dict[str, Any]:
        """Create rating analysis chart"""
        rating_groups = {"4.5-5.0": 0, "4.0-4.5": 0, "3.5-4.0": 0, "3.0-3.5": 0, "<3.0": 0}
        
        for product in products:
            if product.rating >= 4.5:
                rating_groups["4.5-5.0"] += 1
            elif product.rating >= 4.0:
                rating_groups["4.0-4.5"] += 1
            elif product.rating >= 3.5:
                rating_groups["3.5-4.0"] += 1
            elif product.rating >= 3.0:
                rating_groups["3.0-3.5"] += 1
            else:
                rating_groups["<3.0"] += 1
        
        return {
            "type": "bar",
            "title": "Rating Distribution",
            "labels": list(rating_groups.keys()),
            "data": list(rating_groups.values()),
            "colors": ["#2ECC71", "#F1C40F", "#E67E22", "#E74C3C", "#95A5A6"]
        }
    
    def _generate_insights(self, products: List[ProductData], metrics: AnalysisMetrics) -> List[Dict[str, str]]:
        """Generate actionable insights"""
        insights = []
        
        # Price insights
        if metrics.avg_price > 100:
            insights.append({
                "type": "price",
                "title": "High-Value Market",
                "description": f"Average price of ${metrics.avg_price:.2f} indicates premium market segment with higher profit potential.",
                "action": "Consider focusing on quality and branding for better margins."
            })
        
        # Competition insights
        if metrics.competition_level == "low":
            insights.append({
                "type": "competition",
                "title": "Low Competition Opportunity",
                "description": "Many products have low review counts, indicating market gaps.",
                "action": "Target products with <500 reviews for easier market entry."
            })
        
        # Rating insights
        if metrics.avg_rating < 4.0:
            insights.append({
                "type": "quality",
                "title": "Quality Improvement Opportunity",
                "description": f"Average rating of {metrics.avg_rating:.1f} suggests room for quality differentiation.",
                "action": "Focus on solving common customer complaints to achieve higher ratings."
            })
        
        return insights
    
    def _generate_recommendations(self, products: List[ProductData]) -> List[Dict[str, Any]]:
        """Generate specific recommendations"""
        recommendations = []
        
        # Find top opportunities
        top_opportunities = sorted(products, key=lambda p: self._calculate_opportunity_score(p), reverse=True)[:3]
        
        for i, product in enumerate(top_opportunities, 1):
            profit_calc = self.calculate_amazon_profit(product, product.price * 0.3)
            recommendations.append({
                "rank": i,
                "product": product.name,
                "reason": f"Low competition ({product.reviews_count} reviews), good profit potential (${profit_calc['profit']:.2f})",
                "action": "Research supplier costs and test market demand",
                "estimated_investment": f"${product.price * 100:.0f} - ${product.price * 500:.0f}",
                "potential_roi": f"{profit_calc['roi']:.0f}%"
            })
        
        return recommendations

class TikTokShopAgent(BaseScrapingAgent):
    """Specialized agent for TikTok Shop with viral trend analysis"""
    
    def __init__(self):
        super().__init__("tiktok_shop")
        self.viral_indicators = ["trending", "viral", "tiktok made me buy it", "fyp"]
    
    async def scrape_products(self, search_params: Dict[str, Any]) -> List[ProductData]:
        """Scrape TikTok Shop with viral trend analysis"""
        # Implementation would integrate with TikTok Shop MCP tool
        return []
    
    def format_for_ui(self, products: List[ProductData]) -> Dict[str, Any]:
        """Format TikTok Shop data with viral metrics"""
        # Similar structure to Amazon but with TikTok-specific metrics
        return {
            "platform": "TikTok Shop",
            "summary": {"viral_products": 0, "trending_categories": []},
            "table": {"headers": [], "data": []},
            "charts": {},
            "viral_analysis": self._analyze_viral_potential(products)
        }
    
    def _analyze_viral_potential(self, products: List[ProductData]) -> Dict[str, Any]:
        """Analyze viral potential of products"""
        return {
            "viral_score": 0,
            "trending_keywords": [],
            "social_mentions": 0
        }

class UniversalDataFormatter:
    """Universal data formatter for all platforms"""
    
    @staticmethod
    def create_unified_table(data_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Create a unified table format that works across all platforms"""
        return {
            "headers": data_dict.get("table", {}).get("headers", []),
            "rows": data_dict.get("table", {}).get("data", []),
            "pagination": {
                "current_page": 1,
                "total_pages": 1,
                "items_per_page": len(data_dict.get("table", {}).get("data", []))
            },
            "sorting": {
                "enabled": True,
                "default_column": "name",
                "default_direction": "asc"
            },
            "filtering": {
                "enabled": True,
                "filters": data_dict.get("table", {}).get("filterable_columns", [])
            },
            "export": {
                "enabled": True,
                "formats": ["csv", "excel", "json"]
            }
        }
    
    @staticmethod
    def create_chart_configs(charts_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create standardized chart configurations"""
        chart_configs = []
        
        for chart_name, chart_data in charts_data.items():
            config = {
                "id": chart_name,
                "title": chart_data.get("title", chart_name.replace("_", " ").title()),
                "type": chart_data.get("type", "bar"),
                "data": {
                    "labels": chart_data.get("labels", []),
                    "datasets": [{
                        "label": chart_data.get("title", "Data"),
                        "data": chart_data.get("data", []),
                        "backgroundColor": chart_data.get("colors", ["#4ECDC4"])
                    }]
                },
                "options": {
                    "responsive": True,
                    "maintainAspectRatio": False,
                    "plugins": {
                        "legend": {"display": True},
                        "tooltip": {"enabled": True}
                    }
                }
            }
            chart_configs.append(config)
        
        return chart_configs
    
    @staticmethod
    def create_insights_cards(insights: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """Create standardized insight cards"""
        cards = []
        
        for insight in insights:
            card = {
                "type": insight.get("type", "info"),
                "title": insight.get("title", "Insight"),
                "description": insight.get("description", ""),
                "action": insight.get("action", ""),
                "priority": insight.get("priority", "medium"),
                "icon": {
                    "price": "💰",
                    "competition": "🏆",
                    "quality": "⭐",
                    "trend": "📈",
                    "opportunity": "🎯"
                }.get(insight.get("type", "info"), "💡")
            }
            cards.append(card)
        
        return cards

class AgentOrchestrator:
    """Orchestrates multiple specialized agents"""
    
    def __init__(self):
        self.agents = {
            "amazon": AmazonBestSellersAgent(),
            "tiktok_shop": TikTokShopAgent(),
            # Add more agents as needed
        }
        self.formatter = UniversalDataFormatter()
    
    async def run_analysis(self, platform: str, tool: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Run analysis using appropriate specialized agent"""
        agent = self.agents.get(platform)
        if not agent:
            return {"error": f"No agent available for platform: {platform}"}
        
        try:
            # Scrape data
            products = await agent.scrape_products(params)
            
            # Format for UI
            formatted_data = agent.format_for_ui(products)
            
            # Apply universal formatting
            unified_response = {
                "platform": platform,
                "tool": tool,
                "timestamp": datetime.now().isoformat(),
                "summary": formatted_data.get("summary", {}),
                "table": self.formatter.create_unified_table(formatted_data),
                "charts": self.formatter.create_chart_configs(formatted_data.get("charts", {})),
                "insights": self.formatter.create_insights_cards(formatted_data.get("insights", [])),
                "recommendations": formatted_data.get("recommendations", []),
                "raw_data": products  # For conversation system
            }
            
            return unified_response
            
        except Exception as e:
            logger.error(f"Analysis failed for {platform}: {str(e)}")
            return {"error": str(e), "platform": platform, "tool": tool}
    
    def get_supported_platforms(self) -> List[str]:
        """Get list of supported platforms"""
        return list(self.agents.keys())
    
    def get_agent_capabilities(self, platform: str) -> Dict[str, Any]:
        """Get capabilities of a specific agent"""
        agent = self.agents.get(platform)
        if not agent:
            return {}
        
        return {
            "platform": platform,
            "supported_tools": ["best_sellers", "market_analysis"],
            "data_points": ["price", "rating", "reviews", "profit_margin"],
            "analysis_types": ["competition", "profitability", "trends"],
            "export_formats": ["csv", "excel", "json"]
        }
