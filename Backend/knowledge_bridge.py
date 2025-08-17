"""
Cross-Platform Knowledge Sharing Bridge
Enables the TikTok RAG system to leverage insights from analytics platform data and vice versa
"""

import logging
import asyncio
from typing import Dict, Any, List, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel, Field

from agentic_rag_system.agent.models import ChunkResult, TikTokCategory
from analytics_platform.analytics_agents import AnalysisResult, AnalysisType

logger = logging.getLogger(__name__)


class KnowledgeSourceType(str, Enum):
    """Types of knowledge sources"""
    TIKTOK_RAG = "tiktok_rag"
    ANALYTICS = "analytics"
    SCRAPED_DATA = "scraped_data"
    USER_GENERATED = "user_generated"


class InsightLevel(str, Enum):
    """Levels of insight confidence"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class CrossPlatformInsight:
    """Shared insight that can be used across platforms"""
    insight_id: str
    content: str
    source_type: KnowledgeSourceType
    category: str
    confidence: float
    timestamp: datetime
    metadata: Dict[str, Any]
    related_keywords: List[str]
    applicable_contexts: List[str]


@dataclass
class KnowledgeEnrichment:
    """Enrichment data to enhance existing knowledge"""
    enrichment_id: str
    target_content: str
    enrichment_data: Dict[str, Any]
    relevance_score: float
    source_insights: List[CrossPlatformInsight]


class KnowledgeBridge:
    """
    Bridge for sharing knowledge between TikTok RAG system and Analytics platform
    """
    
    def __init__(self):
        """Initialize the knowledge bridge"""
        self.insight_cache = {}
        self.enrichment_cache = {}
        self.cross_references = {}
        
        # Mapping between TikTok categories and analytics types
        self.category_mappings = {
            TikTokCategory.PRODUCT_HUNTING: [AnalysisType.BEST_SELLERS, AnalysisType.GAP_ANALYSIS],
            TikTokCategory.COMPLIANCE: [AnalysisType.COMPETITOR_ANALYSIS],
            TikTokCategory.STRATEGY: [AnalysisType.TREND_ANALYSIS, AnalysisType.COMPETITOR_ANALYSIS],
            TikTokCategory.TRENDS: [AnalysisType.TREND_ANALYSIS, AnalysisType.DEMAND_FORECAST],
        }
        
        logger.info("Knowledge Bridge initialized")
    
    async def enrich_tiktok_knowledge(
        self,
        tiktok_chunks: List[ChunkResult],
        analytics_results: List[AnalysisResult]
    ) -> List[ChunkResult]:
        """
        Enrich TikTok knowledge chunks with analytics insights
        
        Args:
            tiktok_chunks: TikTok knowledge chunks to enrich
            analytics_results: Analytics results to use for enrichment
            
        Returns:
            Enhanced TikTok chunks with analytics insights
        """
        try:
            enriched_chunks = []
            
            for chunk in tiktok_chunks:
                # Find relevant analytics insights
                relevant_analytics = self._find_relevant_analytics(chunk, analytics_results)
                
                if relevant_analytics:
                    # Create enriched chunk
                    enriched_chunk = self._enrich_chunk_with_analytics(chunk, relevant_analytics)
                    enriched_chunks.append(enriched_chunk)
                else:
                    # Keep original chunk if no relevant analytics found
                    enriched_chunks.append(chunk)
            
            logger.info(f"Enriched {len(enriched_chunks)} TikTok chunks with analytics insights")
            return enriched_chunks
            
        except Exception as e:
            logger.error(f"Failed to enrich TikTok knowledge: {e}")
            return tiktok_chunks
    
    async def enrich_analytics_with_tiktok(
        self,
        analytics_result: AnalysisResult,
        tiktok_chunks: List[ChunkResult]
    ) -> AnalysisResult:
        """
        Enrich analytics results with TikTok-specific knowledge
        
        Args:
            analytics_result: Analytics result to enrich
            tiktok_chunks: TikTok knowledge chunks to use for enrichment
            
        Returns:
            Enhanced analytics result with TikTok insights
        """
        try:
            # Find relevant TikTok knowledge
            relevant_tiktok = self._find_relevant_tiktok_knowledge(analytics_result, tiktok_chunks)
            
            if relevant_tiktok:
                # Create enriched analytics result
                enriched_result = self._enrich_analytics_with_tiktok_knowledge(
                    analytics_result, relevant_tiktok
                )
                
                logger.info(f"Enriched analytics result with {len(relevant_tiktok)} TikTok insights")
                return enriched_result
            
            return analytics_result
            
        except Exception as e:
            logger.error(f"Failed to enrich analytics with TikTok knowledge: {e}")
            return analytics_result
    
    def _find_relevant_analytics(
        self,
        chunk: ChunkResult,
        analytics_results: List[AnalysisResult]
    ) -> List[AnalysisResult]:
        """Find analytics results relevant to a TikTok chunk"""
        relevant_results = []
        
        chunk_category = chunk.category
        chunk_keywords = self._extract_keywords(chunk.content)
        
        for result in analytics_results:
            # Check category mapping
            if chunk_category and chunk_category in self.category_mappings:
                if result.analysis_type in self.category_mappings[chunk_category]:
                    relevant_results.append(result)
                    continue
            
            # Check keyword overlap
            result_keywords = self._extract_analytics_keywords(result)
            if self._calculate_keyword_overlap(chunk_keywords, result_keywords) > 0.3:
                relevant_results.append(result)
        
        return relevant_results
    
    def _find_relevant_tiktok_knowledge(
        self,
        analytics_result: AnalysisResult,
        tiktok_chunks: List[ChunkResult]
    ) -> List[ChunkResult]:
        """Find TikTok chunks relevant to analytics result"""
        relevant_chunks = []
        
        analysis_type = analytics_result.analysis_type
        analytics_keywords = self._extract_analytics_keywords(analytics_result)
        
        for chunk in tiktok_chunks:
            # Check category mapping (reverse lookup)
            if chunk.category:
                mapped_types = self.category_mappings.get(chunk.category, [])
                if analysis_type in mapped_types:
                    relevant_chunks.append(chunk)
                    continue
            
            # Check keyword overlap
            chunk_keywords = self._extract_keywords(chunk.content)
            if self._calculate_keyword_overlap(analytics_keywords, chunk_keywords) > 0.3:
                relevant_chunks.append(chunk)
        
        return relevant_chunks
    
    def _enrich_chunk_with_analytics(
        self,
        chunk: ChunkResult,
        analytics_results: List[AnalysisResult]
    ) -> ChunkResult:
        """Enrich a TikTok chunk with analytics insights"""
        # Create enhanced metadata
        enhanced_metadata = chunk.metadata.copy()
        
        # Add analytics insights
        analytics_insights = []
        for result in analytics_results:
            analytics_insights.extend([
                f"📊 {insight}" for insight in result.insights[:2]  # Limit to top 2 insights
            ])
        
        if analytics_insights:
            enhanced_metadata["analytics_insights"] = analytics_insights
            enhanced_metadata["enhanced_with_analytics"] = True
            enhanced_metadata["enhancement_timestamp"] = datetime.now().isoformat()
        
        # Create enriched chunk
        enriched_chunk = ChunkResult(
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            content=chunk.content,
            score=chunk.score,
            metadata=enhanced_metadata,
            document_title=chunk.document_title,
            document_source=chunk.document_source,
            category=chunk.category
        )
        
        return enriched_chunk
    
    def _enrich_analytics_with_tiktok_knowledge(
        self,
        analytics_result: AnalysisResult,
        tiktok_chunks: List[ChunkResult]
    ) -> AnalysisResult:
        """Enrich analytics result with TikTok knowledge"""
        # Extract TikTok insights
        tiktok_insights = []
        for chunk in tiktok_chunks:
            # Extract key insights from chunk content
            insights = self._extract_tiktok_insights(chunk)
            tiktok_insights.extend(insights)
        
        # Create enhanced analytics result
        enhanced_insights = analytics_result.insights.copy()
        enhanced_insights.extend([
            f"🎵 TikTok Context: {insight}" for insight in tiktok_insights[:3]
        ])
        
        enhanced_recommendations = analytics_result.recommendations.copy()
        enhanced_recommendations.extend([
            "Consider TikTok-specific marketing strategies based on platform trends",
            "Leverage TikTok Shop features for product discovery and sales",
            "Align product positioning with TikTok user preferences and behaviors"
        ])
        
        return AnalysisResult(
            analysis_type=analytics_result.analysis_type,
            insights=enhanced_insights,
            metrics=analytics_result.metrics,
            ui_sections=analytics_result.ui_sections,
            csv_data=analytics_result.csv_data,
            recommendations=enhanced_recommendations,
            confidence_score=min(analytics_result.confidence_score + 0.1, 1.0)  # Slight boost
        )
    
    def _extract_keywords(self, content: str) -> List[str]:
        """Extract keywords from content"""
        # Simple keyword extraction - could be enhanced with NLP
        import re
        
        # Remove common words and extract meaningful terms
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that',
            'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they'
        }
        
        # Extract words (3+ characters, alphanumeric)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', content.lower())
        keywords = [word for word in words if word not in stop_words]
        
        # Return unique keywords
        return list(set(keywords))
    
    def _extract_analytics_keywords(self, result: AnalysisResult) -> List[str]:
        """Extract keywords from analytics result"""
        all_text = " ".join(result.insights + result.recommendations)
        return self._extract_keywords(all_text)
    
    def _extract_tiktok_insights(self, chunk: ChunkResult) -> List[str]:
        """Extract actionable insights from TikTok chunk"""
        content = chunk.content.lower()
        insights = []
        
        # Look for strategy-related insights
        if "viral" in content or "trending" in content:
            insights.append("Viral content strategies available")
        
        if "algorithm" in content:
            insights.append("Platform algorithm insights available")
        
        if "product" in content and "hunt" in content:
            insights.append("Product hunting strategies identified")
        
        if "compliance" in content:
            insights.append("Platform compliance requirements noted")
        
        if "creator" in content:
            insights.append("Creator collaboration opportunities identified")
        
        return insights
    
    def _calculate_keyword_overlap(self, keywords1: List[str], keywords2: List[str]) -> float:
        """Calculate overlap between two keyword sets"""
        if not keywords1 or not keywords2:
            return 0.0
        
        set1 = set(keywords1)
        set2 = set(keywords2)
        
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    async def create_cross_platform_insight(
        self,
        content: str,
        source_type: KnowledgeSourceType,
        category: str,
        confidence: float,
        keywords: List[str],
        contexts: List[str],
        metadata: Dict[str, Any] = None
    ) -> CrossPlatformInsight:
        """Create a new cross-platform insight"""
        insight_id = f"{source_type}_{category}_{int(datetime.now().timestamp())}"
        
        insight = CrossPlatformInsight(
            insight_id=insight_id,
            content=content,
            source_type=source_type,
            category=category,
            confidence=confidence,
            timestamp=datetime.now(),
            metadata=metadata or {},
            related_keywords=keywords,
            applicable_contexts=contexts
        )
        
        # Cache the insight
        self.insight_cache[insight_id] = insight
        
        # Update cross-references
        for keyword in keywords:
            if keyword not in self.cross_references:
                self.cross_references[keyword] = []
            self.cross_references[keyword].append(insight_id)
        
        logger.info(f"Created cross-platform insight: {insight_id}")
        return insight
    
    async def find_related_insights(
        self,
        keywords: List[str],
        source_type: Optional[KnowledgeSourceType] = None,
        min_confidence: float = 0.5
    ) -> List[CrossPlatformInsight]:
        """Find insights related to given keywords"""
        related_insight_ids = set()
        
        for keyword in keywords:
            if keyword in self.cross_references:
                related_insight_ids.update(self.cross_references[keyword])
        
        # Filter by criteria
        related_insights = []
        for insight_id in related_insight_ids:
            if insight_id in self.insight_cache:
                insight = self.insight_cache[insight_id]
                
                if source_type and insight.source_type != source_type:
                    continue
                    
                if insight.confidence < min_confidence:
                    continue
                
                related_insights.append(insight)
        
        # Sort by confidence
        related_insights.sort(key=lambda x: x.confidence, reverse=True)
        
        return related_insights
    
    async def cleanup_old_insights(self, max_age_days: int = 7):
        """Clean up old insights from cache"""
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        to_remove = []
        for insight_id, insight in self.insight_cache.items():
            if insight.timestamp < cutoff_date:
                to_remove.append(insight_id)
        
        for insight_id in to_remove:
            insight = self.insight_cache.pop(insight_id, None)
            if insight:
                # Remove from cross-references
                for keyword in insight.related_keywords:
                    if keyword in self.cross_references:
                        self.cross_references[keyword] = [
                            id for id in self.cross_references[keyword] if id != insight_id
                        ]
        
        logger.info(f"Cleaned up {len(to_remove)} old insights")


# Convenience functions for easy integration
async def enrich_tiktok_with_analytics(
    tiktok_chunks: List[ChunkResult],
    analytics_results: List[AnalysisResult]
) -> List[ChunkResult]:
    """Convenience function to enrich TikTok knowledge with analytics"""
    bridge = KnowledgeBridge()
    return await bridge.enrich_tiktok_knowledge(tiktok_chunks, analytics_results)


async def enrich_analytics_with_tiktok(
    analytics_result: AnalysisResult,
    tiktok_chunks: List[ChunkResult]
) -> AnalysisResult:
    """Convenience function to enrich analytics with TikTok knowledge"""
    bridge = KnowledgeBridge()
    return await bridge.enrich_analytics_with_tiktok(analytics_result, tiktok_chunks)
