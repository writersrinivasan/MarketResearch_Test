"""
Response Synthesizer Service - Combines multi-source insights into coherent responses
"""
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class ResponseSynthesizer:
    """Service for synthesizing responses from multiple LLM outputs and data sources."""
    
    def __init__(self):
        self.synthesis_templates = {
            "market_analysis": self._create_market_analysis_template(),
            "competitive_intelligence": self._create_competitive_template(),
            "general_research": self._create_general_template()
        }
    
    async def synthesize_response(
        self,
        query_text: str,
        domain_config: Dict[str, Any],
        llm_responses: List[Dict[str, Any]],
        retrieved_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Synthesize final response from LLM outputs and retrieved data.
        
        Args:
            query_text: Original research query
            domain_config: Domain classification results
            llm_responses: List of LLM response objects
            retrieved_data: List of retrieved data items
            
        Returns:
            Synthesized response with structured content
        """
        
        logger.info(
            "Starting response synthesis",
            llm_responses_count=len(llm_responses),
            data_sources_count=len(retrieved_data),
            domain=domain_config.get("domain")
        )
        
        # Determine response type based on query and domain
        response_type = self._classify_response_type(query_text, domain_config)
        
        # Extract and validate content from LLM responses
        primary_content = self._extract_primary_content(llm_responses)
        
        # Build citations and sources list
        sources = self._build_sources_list(retrieved_data, llm_responses)
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(
            llm_responses, retrieved_data, domain_config
        )
        
        # Structure the final response
        synthesized_response = {
            "query": query_text,
            "response_type": response_type,
            "domain": domain_config.get("domain", "general"),
            "sub_domain": domain_config.get("sub_domain"),
            "content": primary_content,
            "key_insights": self._extract_key_insights(primary_content, retrieved_data),
            "sources": sources,
            "confidence_score": confidence_score,
            "metadata": {
                "processing_timestamp": datetime.utcnow().isoformat(),
                "llm_models_used": [r.get("model", "unknown") for r in llm_responses],
                "data_sources_consulted": list(set(d.get("source", "unknown") for d in retrieved_data)),
                "total_sources": len(sources),
                "synthesis_method": "phase1_basic"
            },
            "recommendations": self._generate_recommendations(primary_content, domain_config),
            "visualization_suggestions": self._suggest_visualizations(query_text, retrieved_data)
        }
        
        # Add compliance and disclaimer information
        synthesized_response["compliance"] = self._add_compliance_info(domain_config)
        
        logger.info(
            "Response synthesis completed",
            response_type=response_type,
            confidence_score=confidence_score,
            sources_count=len(sources)
        )
        
        return synthesized_response
    
    def _classify_response_type(self, query_text: str, domain_config: Dict[str, Any]) -> str:
        """Classify the type of response needed."""
        query_lower = query_text.lower()
        
        if any(word in query_lower for word in ["trend", "forecast", "future", "prediction"]):
            return "trend_analysis"
        elif any(word in query_lower for word in ["competitor", "competition", "vs", "compare"]):
            return "competitive_analysis"
        elif any(word in query_lower for word in ["market size", "market share", "revenue"]):
            return "market_analysis"
        elif any(word in query_lower for word in ["risk", "challenge", "threat", "opportunity"]):
            return "risk_analysis"
        else:
            return "general_research"
    
    def _extract_primary_content(self, llm_responses: List[Dict[str, Any]]) -> str:
        """Extract and clean primary content from LLM responses."""
        if not llm_responses:
            return "No content generated from LLM analysis."
        
        # For Phase 1, use the first (primary) response
        primary_response = llm_responses[0]
        content = primary_response.get("content", "")
        
        # Basic content cleaning
        content = content.strip()
        
        # Remove any system messages or artifacts
        if content.startswith("I'm") or content.startswith("As an AI"):
            # Find the start of actual content
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line.strip() and not line.startswith("I'm") and not line.startswith("As an"):
                    content = "\n".join(lines[i:])
                    break
        
        return content
    
    def _extract_key_insights(self, content: str, retrieved_data: List[Dict[str, Any]]) -> List[str]:
        """Extract key insights from content and data."""
        insights = []
        
        # Extract insights from structured content
        lines = content.split("\n")
        for line in lines:
            line = line.strip()
            # Look for bullet points, numbered items, or key statements
            if (line.startswith("- ") or line.startswith("* ") or 
                line.startswith(tuple(f"{i}." for i in range(1, 10))) or
                "key" in line.lower() or "important" in line.lower()):
                
                clean_insight = line.lstrip("-*0123456789. ").strip()
                if len(clean_insight) > 20:  # Filter out very short items
                    insights.append(clean_insight)
        
        # Add insights from retrieved data
        for data_item in retrieved_data:
            if data_item.get("confidence", 0) > 0.8:  # High confidence data
                content_snippet = data_item.get("content", "")
                if len(content_snippet) > 30 and len(content_snippet) < 200:
                    insights.append(f"[{data_item.get('source', 'External')}] {content_snippet}")
        
        return insights[:10]  # Limit to top 10 insights
    
    def _build_sources_list(
        self, 
        retrieved_data: List[Dict[str, Any]], 
        llm_responses: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Build structured list of sources and citations."""
        sources = []
        
        # Add external data sources
        for i, data_item in enumerate(retrieved_data):
            source_info = {
                "id": f"source_{i+1}",
                "name": data_item.get("source", "Unknown Source"),
                "type": data_item.get("type", "external_data"),
                "confidence": data_item.get("confidence", 0.5),
                "content_preview": data_item.get("content", "")[:100] + "..." if data_item.get("content") else "",
                "url": data_item.get("url"),
                "retrieved_at": datetime.utcnow().isoformat()
            }
            sources.append(source_info)
        
        # Add LLM analysis as sources
        for i, llm_response in enumerate(llm_responses):
            source_info = {
                "id": f"llm_{i+1}",
                "name": f"{llm_response.get('provider', 'Unknown')} {llm_response.get('model', '')}",
                "type": "llm_analysis",
                "confidence": llm_response.get("confidence_score", 0.7),
                "tokens_used": llm_response.get("tokens_total", 0),
                "cost": llm_response.get("cost_estimate", 0),
                "response_time": llm_response.get("response_time", 0)
            }
            sources.append(source_info)
        
        return sources
    
    def _calculate_confidence_score(
        self,
        llm_responses: List[Dict[str, Any]],
        retrieved_data: List[Dict[str, Any]],
        domain_config: Dict[str, Any]
    ) -> float:
        """Calculate overall confidence score for the response."""
        
        # Base confidence from domain classification
        base_confidence = domain_config.get("confidence", 0.5)
        
        # LLM confidence (average of all models)
        llm_confidence = 0.7  # Default
        if llm_responses:
            llm_scores = [r.get("confidence_score", 0.7) for r in llm_responses]
            llm_confidence = sum(llm_scores) / len(llm_scores)
        
        # Data source confidence
        data_confidence = 0.5  # Default
        if retrieved_data:
            data_scores = [d.get("confidence", 0.5) for d in retrieved_data]
            data_confidence = sum(data_scores) / len(data_scores)
        
        # Source diversity bonus
        unique_sources = len(set(d.get("source", "") for d in retrieved_data))
        diversity_bonus = min(unique_sources * 0.1, 0.2)  # Max 20% bonus
        
        # Weighted combination
        final_confidence = (
            base_confidence * 0.2 +
            llm_confidence * 0.5 +
            data_confidence * 0.3 +
            diversity_bonus
        )
        
        return min(final_confidence, 1.0)  # Cap at 1.0
    
    def _generate_recommendations(
        self, 
        content: str, 
        domain_config: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable recommendations based on analysis."""
        
        recommendations = []
        domain = domain_config.get("domain", "general")
        
        # Domain-specific recommendation templates
        if domain == "healthcare":
            recommendations.extend([
                "Monitor regulatory changes and compliance requirements",
                "Evaluate emerging technologies for competitive advantage",
                "Consider partnerships with research institutions"
            ])
        elif domain == "finance":
            recommendations.extend([
                "Assess risk management strategies",
                "Monitor regulatory environment changes",
                "Evaluate digital transformation opportunities"
            ])
        elif domain == "technology":
            recommendations.extend([
                "Track emerging technology trends",
                "Evaluate intellectual property landscape",
                "Consider strategic partnerships or acquisitions"
            ])
        else:
            recommendations.extend([
                "Conduct deeper market segmentation analysis",
                "Monitor competitive landscape changes",
                "Evaluate market entry opportunities"
            ])
        
        # Add content-specific recommendations
        content_lower = content.lower()
        if "growth" in content_lower:
            recommendations.append("Develop strategies to capitalize on identified growth opportunities")
        if "challenge" in content_lower or "risk" in content_lower:
            recommendations.append("Implement risk mitigation strategies for identified challenges")
        if "innovation" in content_lower or "technology" in content_lower:
            recommendations.append("Invest in R&D to maintain technological competitiveness")
        
        return recommendations[:5]  # Limit to 5 recommendations
    
    def _suggest_visualizations(
        self, 
        query_text: str, 
        retrieved_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Suggest appropriate visualizations for the data."""
        
        suggestions = []
        query_lower = query_text.lower()
        
        # Suggest based on query type
        if "trend" in query_lower or "over time" in query_lower:
            suggestions.append({
                "type": "line_chart",
                "title": "Trend Analysis Over Time",
                "description": "Time-series visualization of key metrics"
            })
        
        if "market share" in query_lower or "competition" in query_lower:
            suggestions.append({
                "type": "pie_chart",
                "title": "Market Share Distribution",
                "description": "Competitive landscape visualization"
            })
        
        if "growth" in query_lower or "size" in query_lower:
            suggestions.append({
                "type": "bar_chart",
                "title": "Market Growth Comparison",
                "description": "Comparative analysis of market segments"
            })
        
        # Always suggest a general overview
        suggestions.append({
            "type": "dashboard",
            "title": "Executive Summary Dashboard",
            "description": "Key metrics and insights overview"
        })
        
        return suggestions
    
    def _add_compliance_info(self, domain_config: Dict[str, Any]) -> Dict[str, Any]:
        """Add compliance and disclaimer information."""
        
        compliance_requirements = domain_config.get("compliance_requirements", [])
        
        compliance_info = {
            "applicable_regulations": compliance_requirements,
            "data_privacy": "All data processed in accordance with applicable privacy regulations",
            "disclaimer": "This analysis is for informational purposes only and should not be considered as professional advice",
            "last_updated": datetime.utcnow().isoformat()
        }
        
        # Add domain-specific disclaimers
        domain = domain_config.get("domain")
        if domain == "healthcare":
            compliance_info["medical_disclaimer"] = "This information is not intended as medical advice. Consult healthcare professionals for medical decisions."
        elif domain == "finance":
            compliance_info["financial_disclaimer"] = "This analysis is not investment advice. Past performance does not guarantee future results."
        
        return compliance_info
    
    def _create_market_analysis_template(self) -> Dict[str, Any]:
        """Create template for market analysis responses."""
        return {
            "sections": ["executive_summary", "market_size", "growth_drivers", "competitive_landscape", "opportunities_risks"],
            "required_elements": ["quantitative_data", "sources", "confidence_intervals"]
        }
    
    def _create_competitive_template(self) -> Dict[str, Any]:
        """Create template for competitive analysis responses."""
        return {
            "sections": ["competitor_overview", "market_positioning", "strengths_weaknesses", "strategic_recommendations"],
            "required_elements": ["competitor_profiles", "market_share_data", "swot_analysis"]
        }
    
    def _create_general_template(self) -> Dict[str, Any]:
        """Create template for general research responses."""
        return {
            "sections": ["overview", "key_findings", "analysis", "implications", "recommendations"],
            "required_elements": ["supporting_data", "citations", "confidence_assessment"]
        }
