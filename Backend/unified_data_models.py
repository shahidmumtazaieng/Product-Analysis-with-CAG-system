"""
Unified Data Models
Shared data models between RAG system and analytics platform for seamless data exchange
"""

import logging
from typing import Dict, Any, List, Optional, Union, Literal
from datetime import datetime
from enum import Enum
from uuid import UUID, uuid4
from dataclasses import dataclass, field

from pydantic import BaseModel, Field, ConfigDict, field_validator, computed_field
from pydantic.types import StrictStr, StrictFloat, StrictInt

logger = logging.getLogger(__name__)


# ========================
# Base Enumerations
# ========================

class DataSourceType(str, Enum):
    """Unified data source types"""
    YOUTUBE_TRANSCRIPT = "youtube_transcript"
    FACEBOOK_POST = "facebook_post"
    FACEBOOK_COMMENT = "facebook_comment"
    SCRAPED_ECOMMERCE = "scraped_ecommerce"
    USER_INPUT = "user_input"
    GENERATED_INSIGHT = "generated_insight"


class PlatformType(str, Enum):
    """E-commerce platform types"""
    AMAZON = "amazon"
    EBAY = "ebay" 
    WALMART = "walmart"
    TIKTOK_SHOP = "tiktok_shop"
    SHOPIFY = "shopify"
    GENERIC = "generic"


class ContentCategory(str, Enum):
    """Content categories that span both systems"""
    PRODUCT_HUNTING = "product_hunting"
    COMPLIANCE = "compliance"
    REINSTATEMENT = "reinstatement"
    STRATEGY = "strategy"
    TRENDS = "trends"
    MARKET_ANALYSIS = "market_analysis"
    COMPETITOR_ANALYSIS = "competitor_analysis"
    PRICING_STRATEGY = "pricing_strategy"
    GENERAL = "general"


class ProcessingStatus(str, Enum):
    """Processing status for data items"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


class QualityScore(str, Enum):
    """Data quality scores"""
    EXCELLENT = "excellent"  # 0.9-1.0
    GOOD = "good"           # 0.7-0.89
    FAIR = "fair"           # 0.5-0.69
    POOR = "poor"           # 0.0-0.49


# ========================
# Base Data Models
# ========================

class UnifiedMetadata(BaseModel):
    """Unified metadata model for all data types"""
    source_type: DataSourceType
    platform: Optional[PlatformType] = None
    category: ContentCategory = ContentCategory.GENERAL
    quality_score: StrictFloat = Field(ge=0.0, le=1.0, default=0.5)
    confidence: StrictFloat = Field(ge=0.0, le=1.0, default=0.5)
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    tags: List[str] = Field(default_factory=list)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)
    
    @computed_field
    @property
    def quality_level(self) -> QualityScore:
        """Computed quality level based on score"""
        if self.quality_score >= 0.9:
            return QualityScore.EXCELLENT
        elif self.quality_score >= 0.7:
            return QualityScore.GOOD
        elif self.quality_score >= 0.5:
            return QualityScore.FAIR
        else:
            return QualityScore.POOR
    
    model_config = ConfigDict(use_enum_values=True)


class UnifiedContent(BaseModel):
    """Unified content model"""
    content_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    content: str
    summary: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    language: str = "en"
    word_count: Optional[int] = None
    metadata: UnifiedMetadata
    
    @field_validator('keywords')
    @classmethod
    def validate_keywords(cls, v: List[str]) -> List[str]:
        """Ensure keywords are non-empty and unique"""
        return list(set([kw.strip().lower() for kw in v if kw.strip()]))
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Ensure content is not empty"""
        if not v.strip():
            raise ValueError('Content cannot be empty')
        return v.strip()
    
    def update_word_count(self):
        """Update word count based on content"""
        self.word_count = len(self.content.split())


class UnifiedProduct(BaseModel):
    """Unified product model for e-commerce data"""
    product_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: Optional[str] = None
    price: Optional[StrictFloat] = Field(ge=0.0, default=None)
    currency: str = "USD"
    rating: Optional[StrictFloat] = Field(ge=0.0, le=5.0, default=None)
    reviews_count: Optional[StrictInt] = Field(ge=0, default=None)
    sales_count: Optional[StrictInt] = Field(ge=0, default=None)
    availability: bool = True
    images: List[str] = Field(default_factory=list)  # URLs
    category: Optional[str] = None
    brand: Optional[str] = None
    seller_info: Optional[Dict[str, Any]] = None
    specifications: Dict[str, Any] = Field(default_factory=dict)
    metadata: UnifiedMetadata
    
    @computed_field
    @property
    def popularity_score(self) -> float:
        """Computed popularity score based on ratings and reviews"""
        if not self.rating or not self.reviews_count:
            return 0.0
        
        # Normalize rating (0-5 to 0-1) and apply review count weight
        rating_score = self.rating / 5.0
        review_weight = min(self.reviews_count / 1000, 1.0)  # Cap at 1000 reviews
        
        return rating_score * (0.7 + 0.3 * review_weight)
    
    @field_validator('price')
    @classmethod
    def validate_price(cls, v: Optional[float]) -> Optional[float]:
        """Validate price is positive"""
        if v is not None and v < 0:
            raise ValueError('Price must be non-negative')
        return v


class UnifiedInsight(BaseModel):
    """Unified insight model for analysis results"""
    insight_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    content: str
    insight_type: str  # best_sellers, gap_analysis, etc.
    category: ContentCategory
    confidence: StrictFloat = Field(ge=0.0, le=1.0)
    supporting_data: List[Dict[str, Any]] = Field(default_factory=list)
    related_products: List[str] = Field(default_factory=list)  # product_ids
    related_content: List[str] = Field(default_factory=list)   # content_ids
    actionable_recommendations: List[str] = Field(default_factory=list)
    metadata: UnifiedMetadata
    
    def add_supporting_data(self, data: Dict[str, Any]):
        """Add supporting data for the insight"""
        self.supporting_data.append({
            **data,
            "added_at": datetime.now().isoformat()
        })


class UnifiedSearchResult(BaseModel):
    """Unified search result model"""
    result_id: str = Field(default_factory=lambda: str(uuid4()))
    query: str
    result_type: Literal["content", "product", "insight"]
    item_id: str  # ID of the content/product/insight
    relevance_score: StrictFloat = Field(ge=0.0, le=1.0)
    search_method: str  # vector, hybrid, graph, etc.
    result_data: Dict[str, Any]  # The actual result object
    highlights: List[str] = Field(default_factory=list)
    metadata: UnifiedMetadata


class UnifiedAnalysisRequest(BaseModel):
    """Unified analysis request model"""
    request_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    session_id: str
    analysis_type: str
    query: Optional[str] = None
    target_platform: Optional[PlatformType] = None
    target_category: Optional[ContentCategory] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    context_data: Dict[str, Any] = Field(default_factory=dict)
    requested_at: datetime = Field(default_factory=datetime.now)
    priority: int = Field(ge=1, le=10, default=5)
    
    @field_validator('user_id', 'session_id', 'analysis_type')
    @classmethod
    def validate_required_strings(cls, v: str) -> str:
        """Ensure required string fields are not empty"""
        if not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()


class UnifiedAnalysisResult(BaseModel):
    """Unified analysis result model"""
    result_id: str = Field(default_factory=lambda: str(uuid4()))
    request_id: str
    analysis_type: str
    status: ProcessingStatus
    insights: List[UnifiedInsight] = Field(default_factory=list)
    products: List[UnifiedProduct] = Field(default_factory=list)
    content: List[UnifiedContent] = Field(default_factory=list)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    recommendations: List[str] = Field(default_factory=list)
    confidence: StrictFloat = Field(ge=0.0, le=1.0, default=0.5)
    processing_time: Optional[StrictFloat] = None
    error_message: Optional[str] = None
    ui_components: List[Dict[str, Any]] = Field(default_factory=list)
    completed_at: Optional[datetime] = None
    metadata: UnifiedMetadata


# ========================
# Conversation Models
# ========================

class UnifiedMessage(BaseModel):
    """Unified message model for conversations"""
    message_id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    user_id: str
    role: Literal["user", "assistant", "system", "agent"]
    content: str
    message_type: str = "text"  # text, analysis, insight, etc.
    attachments: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[UnifiedSearchResult] = Field(default_factory=list)
    insights: List[UnifiedInsight] = Field(default_factory=list)
    products: List[UnifiedProduct] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: UnifiedMetadata
    
    def add_source(self, source: UnifiedSearchResult):
        """Add a source to the message"""
        self.sources.append(source)
    
    def add_insight(self, insight: UnifiedInsight):
        """Add an insight to the message"""
        self.insights.append(insight)


class UnifiedConversation(BaseModel):
    """Unified conversation model"""
    conversation_id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    user_id: str
    title: Optional[str] = None
    messages: List[UnifiedMessage] = Field(default_factory=list)
    context: Dict[str, Any] = Field(default_factory=dict)
    preferences: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    last_active: datetime = Field(default_factory=datetime.now)
    metadata: UnifiedMetadata
    
    def add_message(self, message: UnifiedMessage):
        """Add a message to the conversation"""
        self.messages.append(message)
        self.last_active = datetime.now()
    
    def get_recent_messages(self, limit: int = 10) -> List[UnifiedMessage]:
        """Get recent messages"""
        return self.messages[-limit:]


# ========================
# Cache Models
# ========================

class UnifiedCacheEntry(BaseModel):
    """Unified cache entry model"""
    cache_key: str
    data_hash: str
    data: Dict[str, Any]
    cache_type: str  # analysis, conversation, scraped_data, etc.
    ttl_seconds: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: datetime = Field(default_factory=datetime.now)
    access_count: int = 0
    metadata: UnifiedMetadata
    
    def update_access(self):
        """Update access tracking"""
        self.last_accessed = datetime.now()
        self.access_count += 1
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        if not self.ttl_seconds:
            return False
        
        elapsed = (datetime.now() - self.created_at).total_seconds()
        return elapsed > self.ttl_seconds


# ========================
# Integration Models
# ========================

class UnifiedDataExchange(BaseModel):
    """Model for data exchange between systems"""
    exchange_id: str = Field(default_factory=lambda: str(uuid4()))
    source_system: Literal["tiktok_rag", "analytics", "streaming", "cache"]
    target_system: Literal["tiktok_rag", "analytics", "streaming", "cache"]
    operation: Literal["create", "read", "update", "delete", "enrich"]
    data_type: str
    data_payload: Dict[str, Any]
    transformation_rules: Dict[str, Any] = Field(default_factory=dict)
    status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    processed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: UnifiedMetadata


class UnifiedEvent(BaseModel):
    """Unified event model for system-wide events"""
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    source_system: str
    event_data: Dict[str, Any]
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: UnifiedMetadata


# ========================
# Data Transformation Utilities
# ========================

class DataTransformer:
    """Utility class for transforming between different data formats"""
    
    @staticmethod
    def content_to_chunk_result(content: UnifiedContent) -> Dict[str, Any]:
        """Transform UnifiedContent to RAG ChunkResult format"""
        return {
            "chunk_id": content.content_id,
            "document_id": content.content_id,
            "content": content.content,
            "score": content.metadata.confidence,
            "metadata": {
                "source_type": content.metadata.source_type,
                "category": content.metadata.category,
                "quality_score": content.metadata.quality_score,
                "keywords": content.keywords,
                "created_at": content.metadata.created_at.isoformat(),
                **content.metadata.custom_fields
            },
            "document_title": content.title,
            "document_source": content.metadata.source_type,
            "category": content.metadata.category
        }
    
    @staticmethod
    def product_to_analytics_format(product: UnifiedProduct) -> Dict[str, Any]:
        """Transform UnifiedProduct to analytics format"""
        return {
            "id": product.product_id,
            "title": product.title,
            "description": product.description,
            "price": product.price,
            "currency": product.currency,
            "rating": product.rating,
            "reviews_count": product.reviews_count,
            "sales_count": product.sales_count,
            "availability": product.availability,
            "images": product.images,
            "category": product.category,
            "brand": product.brand,
            "seller_info": product.seller_info,
            "specifications": product.specifications,
            "popularity_score": product.popularity_score,
            "platform": product.metadata.platform,
            "quality_score": product.metadata.quality_score,
            "processing_status": product.metadata.processing_status
        }
    
    @staticmethod
    def insight_to_analysis_result(insights: List[UnifiedInsight]) -> Dict[str, Any]:
        """Transform UnifiedInsights to AnalysisResult format"""
        if not insights:
            return {}
        
        primary_insight = insights[0]
        
        return {
            "analysis_type": primary_insight.insight_type,
            "insights": [insight.content for insight in insights],
            "metrics": {
                "total_insights": len(insights),
                "average_confidence": sum(i.confidence for i in insights) / len(insights),
                "categories": list(set(i.category for i in insights))
            },
            "recommendations": [
                rec for insight in insights 
                for rec in insight.actionable_recommendations
            ],
            "confidence_score": sum(i.confidence for i in insights) / len(insights)
        }


# ========================
# Validation Utilities
# ========================

class DataValidator:
    """Utility class for data validation across systems"""
    
    @staticmethod
    def validate_content_quality(content: UnifiedContent) -> List[str]:
        """Validate content quality and return issues"""
        issues = []
        
        if len(content.content) < 50:
            issues.append("Content is too short")
        
        if not content.keywords:
            issues.append("No keywords provided")
        
        if content.metadata.quality_score < 0.3:
            issues.append("Quality score is too low")
        
        if not content.title.strip():
            issues.append("Title is empty")
        
        return issues
    
    @staticmethod
    def validate_product_data(product: UnifiedProduct) -> List[str]:
        """Validate product data and return issues"""
        issues = []
        
        if product.price is not None and product.price <= 0:
            issues.append("Invalid price")
        
        if product.rating is not None and (product.rating < 0 or product.rating > 5):
            issues.append("Invalid rating")
        
        if not product.title.strip():
            issues.append("Product title is empty")
        
        if product.metadata.quality_score < 0.4:
            issues.append("Product data quality is low")
        
        return issues


# Export all models for easy importing
__all__ = [
    # Enums
    "DataSourceType", "PlatformType", "ContentCategory", "ProcessingStatus", "QualityScore",
    
    # Core Models
    "UnifiedMetadata", "UnifiedContent", "UnifiedProduct", "UnifiedInsight", 
    "UnifiedSearchResult", "UnifiedAnalysisRequest", "UnifiedAnalysisResult",
    
    # Conversation Models
    "UnifiedMessage", "UnifiedConversation",
    
    # Cache Models
    "UnifiedCacheEntry",
    
    # Integration Models
    "UnifiedDataExchange", "UnifiedEvent",
    
    # Utilities
    "DataTransformer", "DataValidator"
]
