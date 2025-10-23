"""
Domain Selector Service - Identifies business verticals and activates relevant knowledge
"""
import re
from typing import Dict, Any, Optional, List
import structlog

logger = structlog.get_logger(__name__)


class DomainSelector:
    """Service for classifying queries into business domains and configuring processing."""
    
    def __init__(self):
        self.domain_patterns = {
            "healthcare": {
                "keywords": [
                    "health", "medical", "patient", "doctor", "hospital", "clinic",
                    "pharmaceutical", "drug", "medicine", "therapy", "treatment",
                    "dental", "surgery", "diagnostic", "healthcare", "biotech",
                    "clinical", "pharma", "medical device", "fda"
                ],
                "sub_domains": {
                    "dentistry": ["dental", "tooth", "implant", "orthodontic", "oral"],
                    "cardiology": ["heart", "cardiac", "cardiovascular", "cardiology"],
                    "oncology": ["cancer", "tumor", "oncology", "chemotherapy", "radiation"],
                    "pharma": ["pharmaceutical", "drug", "medicine", "clinical trial"]
                },
                "data_sources": ["pubmed", "clinicaltrials", "fda_databases"],
                "compliance": ["HIPAA", "FDA"]
            },
            "finance": {
                "keywords": [
                    "finance", "financial", "bank", "banking", "investment", "trading",
                    "stock", "market", "equity", "bond", "loan", "credit", "insurance",
                    "fintech", "cryptocurrency", "blockchain", "payment", "wealth"
                ],
                "sub_domains": {
                    "banking": ["bank", "lending", "deposit", "mortgage", "loan"],
                    "investment": ["investment", "portfolio", "fund", "equity", "trading"],
                    "insurance": ["insurance", "policy", "claim", "underwriting", "risk"],
                    "fintech": ["fintech", "digital payment", "mobile banking", "cryptocurrency"]
                },
                "data_sources": ["bloomberg", "yahoo_finance", "sec_filings"],
                "compliance": ["SOX", "PCI_DSS"]
            },
            "technology": {
                "keywords": [
                    "technology", "tech", "software", "hardware", "ai", "artificial intelligence",
                    "machine learning", "blockchain", "iot", "internet of things", "cloud",
                    "cybersecurity", "data", "analytics", "digital", "automation"
                ],
                "sub_domains": {
                    "ai_ml": ["ai", "artificial intelligence", "machine learning", "neural network"],
                    "blockchain": ["blockchain", "cryptocurrency", "smart contract", "defi"],
                    "cybersecurity": ["cybersecurity", "security", "firewall", "encryption", "breach"],
                    "cloud": ["cloud computing", "aws", "azure", "gcp", "saas", "paas"]
                },
                "data_sources": ["arxiv", "github", "patent_databases", "tech_news"],
                "compliance": ["GDPR", "CCPA"]
            },
            "retail": {
                "keywords": [
                    "retail", "ecommerce", "e-commerce", "shopping", "consumer", "product",
                    "brand", "fashion", "apparel", "goods", "store", "marketplace",
                    "customer", "sales", "revenue", "supply chain"
                ],
                "sub_domains": {
                    "ecommerce": ["ecommerce", "e-commerce", "online shopping", "marketplace"],
                    "fashion": ["fashion", "apparel", "clothing", "luxury", "accessories"],
                    "fmcg": ["consumer goods", "fmcg", "packaged goods", "beverages", "food"]
                },
                "data_sources": ["retail_apis", "consumer_reports", "market_research"],
                "compliance": ["GDPR", "CCPA"]
            },
            "energy": {
                "keywords": [
                    "energy", "oil", "gas", "renewable", "solar", "wind", "electricity",
                    "power", "utility", "coal", "nuclear", "hydroelectric", "battery",
                    "grid", "carbon", "emission", "sustainability"
                ],
                "sub_domains": {
                    "renewable": ["solar", "wind", "renewable", "clean energy", "green"],
                    "oil_gas": ["oil", "gas", "petroleum", "drilling", "refinery"],
                    "utilities": ["utility", "electricity", "power grid", "transmission"]
                },
                "data_sources": ["energy_apis", "government_data", "environmental_reports"],
                "compliance": ["EPA", "DOE"]
            },
            "automotive": {
                "keywords": [
                    "automotive", "car", "vehicle", "automobile", "truck", "motorcycle",
                    "electric vehicle", "ev", "autonomous", "self-driving", "manufacturing",
                    "transportation", "mobility", "fleet"
                ],
                "sub_domains": {
                    "electric": ["electric vehicle", "ev", "battery", "charging", "tesla"],
                    "autonomous": ["autonomous", "self-driving", "adas", "lidar", "sensors"],
                    "manufacturing": ["manufacturing", "assembly", "production", "supply chain"]
                },
                "data_sources": ["automotive_apis", "patent_databases", "industry_reports"],
                "compliance": ["DOT", "NHTSA"]
            }
        }
    
    async def classify_domain(
        self,
        query_text: str,
        domain_hint: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Classify the query into a business domain and return configuration.
        
        Args:
            query_text: The research query text
            domain_hint: Optional hint about the expected domain
            
        Returns:
            Domain configuration dictionary
        """
        query_lower = query_text.lower()
        
        # If domain hint is provided and valid, use it with high confidence
        if domain_hint and domain_hint.lower() in self.domain_patterns:
            domain_config = self.domain_patterns[domain_hint.lower()]
            sub_domain = self._identify_sub_domain(query_lower, domain_config)
            
            return {
                "domain": domain_hint.lower(),
                "sub_domain": sub_domain,
                "confidence": 0.9,  # High confidence due to explicit hint
                "data_sources": domain_config["data_sources"],
                "compliance_requirements": domain_config["compliance"],
                "knowledge_sources": self._get_knowledge_sources(domain_hint.lower(), sub_domain)
            }
        
        # Score each domain based on keyword matching
        domain_scores = {}
        
        for domain_name, domain_config in self.domain_patterns.items():
            score = 0
            matched_keywords = []
            
            # Check primary keywords
            for keyword in domain_config["keywords"]:
                if keyword in query_lower:
                    score += 1
                    matched_keywords.append(keyword)
            
            # Boost score for exact sub-domain matches
            for sub_domain, sub_keywords in domain_config["sub_domains"].items():
                for sub_keyword in sub_keywords:
                    if sub_keyword in query_lower:
                        score += 2  # Higher weight for specific sub-domain matches
                        matched_keywords.append(f"{sub_domain}:{sub_keyword}")
            
            if score > 0:
                domain_scores[domain_name] = {
                    "score": score,
                    "matched_keywords": matched_keywords,
                    "confidence": min(score / 5.0, 1.0)  # Normalize to 0-1 scale
                }
        
        logger.info(
            "Domain classification results",
            query_length=len(query_text),
            domain_scores=domain_scores
        )
        
        # Select the domain with the highest score
        if not domain_scores:
            # Default to general/technology domain if no specific matches
            return self._get_default_domain_config()
        
        best_domain = max(domain_scores.keys(), key=lambda d: domain_scores[d]["score"])
        best_score_info = domain_scores[best_domain]
        domain_config = self.domain_patterns[best_domain]
        
        # Identify sub-domain
        sub_domain = self._identify_sub_domain(query_lower, domain_config)
        
        return {
            "domain": best_domain,
            "sub_domain": sub_domain,
            "confidence": best_score_info["confidence"],
            "matched_keywords": best_score_info["matched_keywords"],
            "data_sources": domain_config["data_sources"],
            "compliance_requirements": domain_config["compliance"],
            "knowledge_sources": self._get_knowledge_sources(best_domain, sub_domain)
        }
    
    def _identify_sub_domain(self, query_lower: str, domain_config: Dict[str, Any]) -> Optional[str]:
        """Identify the most relevant sub-domain within a domain."""
        sub_domain_scores = {}
        
        for sub_domain, keywords in domain_config["sub_domains"].items():
            score = sum(1 for keyword in keywords if keyword in query_lower)
            if score > 0:
                sub_domain_scores[sub_domain] = score
        
        if sub_domain_scores:
            return max(sub_domain_scores.keys(), key=lambda sd: sub_domain_scores[sd])
        
        return None
    
    def _get_knowledge_sources(self, domain: str, sub_domain: Optional[str]) -> List[str]:
        """Get relevant knowledge sources for domain and sub-domain."""
        sources = []
        
        # Add domain-specific sources
        if domain == "healthcare":
            sources.extend(["medical_journals", "clinical_databases", "drug_databases"])
            if sub_domain == "dentistry":
                sources.extend(["dental_journals", "dental_device_databases"])
            elif sub_domain == "pharma":
                sources.extend(["fda_orange_book", "clinical_trials_database"])
        
        elif domain == "finance":
            sources.extend(["financial_databases", "regulatory_filings", "market_data"])
            if sub_domain == "banking":
                sources.extend(["banking_regulations", "fed_reports"])
            elif sub_domain == "investment":
                sources.extend(["sec_filings", "investment_databases"])
        
        elif domain == "technology":
            sources.extend(["tech_databases", "patent_databases", "research_papers"])
            if sub_domain == "ai_ml":
                sources.extend(["ai_research_papers", "ml_datasets"])
            elif sub_domain == "blockchain":
                sources.extend(["blockchain_databases", "cryptocurrency_data"])
        
        # Add general sources
        sources.extend(["news_apis", "market_research_reports", "government_databases"])
        
        return sources
    
    def _get_default_domain_config(self) -> Dict[str, Any]:
        """Get default configuration when no specific domain is detected."""
        return {
            "domain": "general",
            "sub_domain": None,
            "confidence": 0.3,
            "matched_keywords": [],
            "data_sources": ["general_apis", "news_apis", "web_search"],
            "compliance_requirements": ["GDPR"],
            "knowledge_sources": ["general_knowledge", "news_apis", "web_search"]
        }
    
    def get_supported_domains(self) -> List[str]:
        """Get list of supported domains."""
        return list(self.domain_patterns.keys())
    
    def get_domain_info(self, domain: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific domain."""
        return self.domain_patterns.get(domain)
