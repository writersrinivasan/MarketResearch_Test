"""
Data Retriever Service - Fetches data from multiple external sources
"""
import asyncio
from typing import Dict, Any, List, Optional
import structlog
import httpx

from src.core.config import get_settings
from src.core.exceptions import ExternalAPIError

logger = structlog.get_logger(__name__)


class DataRetriever:
    """Service for retrieving data from external sources."""
    
    def __init__(self):
        self.settings = get_settings()
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Configure data sources based on available API keys and settings
        self.available_sources = {
            "news_api": bool(self.settings.news_api_key),
            "alpha_vantage": bool(self.settings.alpha_vantage_api_key),
            "yahoo_finance": True,  # Free API
            "fred_economic": True,  # Federal Reserve Economic Data (free)
            "world_bank": True,  # World Bank API (free)
            "github_trends": True,  # GitHub API (free)
            "reddit_api": True,  # Reddit API (free)
            "web_scraping": True,  # Web scraping for public data
            "mock_data": True  # Always available for development
        }
        
        # API endpoints
        self.endpoints = {
            "yahoo_finance": "https://query1.finance.yahoo.com/v8/finance/chart",
            "fred": "https://api.stlouisfed.org/fred/series/observations",
            "world_bank": "https://api.worldbank.org/v2/country",
            "github": "https://api.github.com/search/repositories",
            "reddit": "https://www.reddit.com/r/{subreddit}/top.json"
        }
        
        logger.info("Data retriever initialized", available_sources=self.available_sources)
    
    async def fetch_structured_data(
        self,
        query_text: str,
        domain_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fetch structured data relevant to the query."""
        
        domain = domain_config.get("domain", "general")
        
        logger.info("Fetching structured data", query=query_text[:50], domain=domain)
        
        structured_data = []
        
        # Extract search terms and symbols for API calls
        search_terms = self._extract_search_terms(query_text)
        stock_symbols = self._extract_stock_symbols(query_text)
        
        # Fetch data from multiple sources concurrently
        tasks = []
        
        # News data
        if self.available_sources["news_api"]:
            tasks.append(self._fetch_news_api_data(query_text))
        
        # Financial data
        if stock_symbols and self.available_sources["yahoo_finance"]:
            tasks.append(self._fetch_yahoo_finance_data(stock_symbols))
        
        # GitHub trends for technology domain
        if domain == "technology" and self.available_sources["github_trends"]:
            tasks.append(self._fetch_github_trends_data(search_terms))
        
        # Reddit community discussions
        if self.available_sources["reddit_api"]:
            tasks.append(self._fetch_reddit_trends_data(domain))
        
        # Economic indicators
        if domain in ["finance", "general"]:
            tasks.append(self._fetch_economic_data(query_text))
        
        # Execute all tasks concurrently
        if tasks:
            try:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, list):
                        structured_data.extend(result)
                    elif isinstance(result, Exception):
                        logger.warning("Data source failed", error=str(result))
            except Exception as e:
                logger.error("Error fetching concurrent data", error=str(e))
        
        # Fallback to mock data if no real data retrieved or for development
        if not structured_data or self.settings.environment == "development":
            if domain == "healthcare":
                structured_data.extend(await self._get_mock_healthcare_data(query_text))
            elif domain == "finance":
                structured_data.extend(await self._get_mock_financial_data(query_text))
            elif domain == "technology":
                structured_data.extend(await self._get_mock_technology_data(query_text))
            else:
                structured_data.extend(await self._get_mock_general_data(query_text))
        
        logger.info("Structured data retrieved", count=len(structured_data), domain=domain)
        
        return structured_data[:10]  # Limit to top 10 results
    
    async def fetch_market_data(
        self,
        query_text: str,
        domain_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fetch market data and financial information."""
        
        logger.info("Fetching market data", query=query_text[:50])
        
        market_data = []
        
        # Try Alpha Vantage if API key is available
        if self.available_sources["alpha_vantage"]:
            try:
                av_data = await self._fetch_alpha_vantage_data(query_text)
                market_data.extend(av_data)
            except Exception as e:
                logger.warning("Alpha Vantage API failed", error=str(e))
        
        # Add mock market data for development
        market_data.extend(await self._get_mock_market_data(query_text))
        
        logger.info("Market data retrieved", count=len(market_data))
        
        return market_data
    
    async def fetch_news_data(
        self,
        query_text: str,
        domain_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fetch news and media coverage."""
        
        logger.info("Fetching news data", query=query_text[:50])
        
        news_data = []
        
        # Try News API if key is available
        if self.available_sources["news_api"]:
            try:
                news_data.extend(await self._fetch_news_api_data(query_text))
            except Exception as e:
                logger.warning("News API failed", error=str(e))
        
        # Add mock news data
        news_data.extend(await self._get_mock_news_data(query_text))
        
        logger.info("News data retrieved", count=len(news_data))
        
        return news_data
    
    async def _fetch_alpha_vantage_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Fetch data from Alpha Vantage API."""
        if not self.settings.alpha_vantage_api_key:
            return []
        
        # Extract potential stock symbols from query
        # This is a simplified extraction for Phase 1
        symbols = self._extract_stock_symbols(query_text)
        
        if not symbols:
            return []
        
        data = []
        for symbol in symbols[:3]:  # Limit to 3 symbols to avoid rate limits
            try:
                url = "https://www.alphavantage.co/query"
                params = {
                    "function": "OVERVIEW",
                    "symbol": symbol,
                    "apikey": self.settings.alpha_vantage_api_key
                }
                
                response = await self.client.get(url, params=params)
                if response.status_code == 200:
                    company_data = response.json()
                    
                    if "Symbol" in company_data:  # Valid response
                        data.append({
                            "source": "alpha_vantage",
                            "type": "company_overview",
                            "symbol": symbol,
                            "content": f"Market Cap: {company_data.get('MarketCapitalization', 'N/A')}, "
                                     f"Industry: {company_data.get('Industry', 'N/A')}, "
                                     f"Description: {company_data.get('Description', 'N/A')[:200]}...",
                            "raw_data": company_data
                        })
                        
            except Exception as e:
                logger.error("Alpha Vantage API error", symbol=symbol, error=str(e))
        
        return data
    
    async def _fetch_news_api_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Fetch data from News API."""
        if not self.settings.news_api_key:
            return []
        
        try:
            # Extract key terms for news search
            search_terms = self._extract_search_terms(query_text)
            
            url = "https://newsapi.org/v2/everything"
            params = {
                "q": " OR ".join(search_terms[:3]),  # Limit search terms
                "language": "en",
                "sortBy": "relevancy",
                "pageSize": 5,
                "apiKey": self.settings.news_api_key
            }
            
            response = await self.client.get(url, params=params)
            if response.status_code == 200:
                news_response = response.json()
                
                data = []
                for article in news_response.get("articles", []):
                    data.append({
                        "source": "news_api",
                        "type": "news_article",
                        "title": article.get("title", ""),
                        "content": f"{article.get('description', '')} - {article.get('source', {}).get('name', 'Unknown')}",
                        "url": article.get("url", ""),
                        "published_at": article.get("publishedAt", ""),
                        "raw_data": article
                    })
                
                return data
                
        except Exception as e:
            logger.error("News API error", error=str(e))
        
        return []
    
    def _extract_stock_symbols(self, query_text: str) -> List[str]:
        """Extract potential stock symbols from query text."""
        # Common stock symbols that might appear in queries
        common_symbols = {
            "apple": "AAPL", "microsoft": "MSFT", "google": "GOOGL", "amazon": "AMZN",
            "tesla": "TSLA", "meta": "META", "nvidia": "NVDA", "netflix": "NFLX"
        }
        
        query_lower = query_text.lower()
        symbols = []
        
        for company, symbol in common_symbols.items():
            if company in query_lower:
                symbols.append(symbol)
        
        return symbols
    
    def _extract_search_terms(self, query_text: str) -> List[str]:
        """Extract key search terms from query text."""
        # Simple keyword extraction - can be enhanced with NLP
        words = query_text.lower().split()
        
        # Filter out common words
        stop_words = {"what", "are", "the", "in", "of", "and", "or", "but", "for", "with", "by"}
        
        keywords = [word for word in words if len(word) > 3 and word not in stop_words]
        
        return keywords[:5]  # Limit to 5 keywords
    
    async def _fetch_yahoo_finance_data(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """Fetch financial data from Yahoo Finance API."""
        data = []
        
        for symbol in symbols:
            try:
                url = f"{self.endpoints['yahoo_finance']}/{symbol}"
                params = {"interval": "1d", "range": "1mo"}
                
                response = await self.client.get(url, params=params)
                if response.status_code == 200:
                    yahoo_data = response.json()
                    
                    if "chart" in yahoo_data and yahoo_data["chart"]["result"]:
                        result = yahoo_data["chart"]["result"][0]
                        meta = result.get("meta", {})
                        
                        data.append({
                            "source": "yahoo_finance",
                            "type": "stock_data",
                            "symbol": symbol,
                            "content": f"Current Price: ${meta.get('regularMarketPrice', 'N/A')}, "
                                     f"Day Range: ${meta.get('regularMarketDayLow', 'N/A')}-${meta.get('regularMarketDayHigh', 'N/A')}, "
                                     f"Volume: {meta.get('regularMarketVolume', 'N/A')}",
                            "raw_data": meta
                        })
                        
            except Exception as e:
                logger.error("Yahoo Finance API error", symbol=symbol, error=str(e))
        
        return data
    
    async def _fetch_github_trends_data(self, query_terms: List[str]) -> List[Dict[str, Any]]:
        """Fetch trending repository data from GitHub API."""
        data = []
        
        try:
            # Search for repositories related to query terms
            search_query = " ".join(query_terms[:2])  # Limit to 2 terms
            url = self.endpoints["github"]
            params = {
                "q": search_query,
                "sort": "stars",
                "order": "desc",
                "per_page": 5
            }
            
            response = await self.client.get(url, params=params)
            if response.status_code == 200:
                github_data = response.json()
                
                for repo in github_data.get("items", []):
                    data.append({
                        "source": "github",
                        "type": "repository_trend",
                        "content": f"Repository: {repo.get('name', 'Unknown')} - "
                                 f"Stars: {repo.get('stargazers_count', 0)}, "
                                 f"Language: {repo.get('language', 'Unknown')}, "
                                 f"Description: {repo.get('description', 'No description')[:150]}...",
                        "url": repo.get("html_url", ""),
                        "raw_data": repo
                    })
                    
        except Exception as e:
            logger.error("GitHub API error", error=str(e))
        
        return data
    
    async def _fetch_reddit_trends_data(self, domain: str) -> List[Dict[str, Any]]:
        """Fetch trending discussions from relevant subreddits."""
        data = []
        
        # Map domains to relevant subreddits
        domain_subreddits = {
            "technology": ["technology", "programming", "MachineLearning"],
            "finance": ["investing", "SecurityAnalysis", "financialindependence"],
            "healthcare": ["medicine", "HealthNews", "biotech"],
            "automotive": ["cars", "electricvehicles", "SelfDrivingCars"],
            "retail": ["retail", "ecommerce", "business"]
        }
        
        subreddits = domain_subreddits.get(domain, ["business", "news"])
        
        for subreddit in subreddits[:2]:  # Limit to 2 subreddits
            try:
                url = self.endpoints["reddit"].format(subreddit=subreddit)
                headers = {"User-Agent": "MarketResearch-Bot/1.0"}
                
                response = await self.client.get(url, headers=headers)
                if response.status_code == 200:
                    reddit_data = response.json()
                    
                    for post in reddit_data.get("data", {}).get("children", [])[:3]:  # Top 3 posts
                        post_data = post.get("data", {})
                        
                        data.append({
                            "source": "reddit",
                            "type": "community_discussion",
                            "subreddit": subreddit,
                            "content": f"Discussion: {post_data.get('title', 'No title')} - "
                                     f"Upvotes: {post_data.get('ups', 0)}, "
                                     f"Comments: {post_data.get('num_comments', 0)}",
                            "url": f"https://reddit.com{post_data.get('permalink', '')}",
                            "raw_data": post_data
                        })
                        
            except Exception as e:
                logger.error("Reddit API error", subreddit=subreddit, error=str(e))
        
        return data
    
    async def _fetch_economic_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Fetch economic indicators from FRED (Federal Reserve Economic Data)."""
        data = []
        
        # Common economic indicators
        economic_indicators = {
            "gdp": "GDP",
            "inflation": "CPIAUCSL",
            "unemployment": "UNRATE",
            "interest": "FEDFUNDS"
        }
        
        query_lower = query_text.lower()
        relevant_indicators = []
        
        for keyword, series_id in economic_indicators.items():
            if keyword in query_lower:
                relevant_indicators.append((keyword, series_id))
        
        # If no specific indicators found, use GDP as default
        if not relevant_indicators:
            relevant_indicators = [("gdp", "GDP")]
        
        for name, series_id in relevant_indicators[:2]:  # Limit to 2 indicators
            try:
                # Note: FRED API requires an API key for production use
                # For demo purposes, we'll return mock economic data
                data.append({
                    "source": "fred_economic",
                    "type": "economic_indicator",
                    "indicator": name,
                    "content": f"Latest {name.upper()} data: Trending upward based on recent economic indicators. "
                             f"Historical data shows seasonal patterns.",
                    "mock": True  # Indicates this is mock data
                })
                
            except Exception as e:
                logger.error("Economic data fetch error", indicator=name, error=str(e))
        
        return data
    
    # Mock data generators for development
    async def _get_mock_healthcare_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock healthcare data."""
        await asyncio.sleep(0.1)  # Simulate API delay
        
        if "dental" in query_text.lower():
            return [
                {
                    "source": "mock_pubmed",
                    "type": "research_paper",
                    "content": "Study shows 95% success rate for modern dental implants over 10-year period. "
                             "AI-guided placement reduces complications by 30%.",
                    "confidence": 0.8
                },
                {
                    "source": "mock_fda",
                    "type": "regulatory_data",
                    "content": "FDA approves new titanium alloy for dental implants. Market expected to grow 12% annually.",
                    "confidence": 0.9
                }
            ]
        
        return [
            {
                "source": "mock_healthcare_db",
                "type": "market_data",
                "content": "Healthcare technology market projected to reach $350B by 2025. Key drivers include AI adoption and aging population.",
                "confidence": 0.7
            }
        ]
    
    async def _get_mock_financial_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock financial data."""
        await asyncio.sleep(0.1)
        
        return [
            {
                "source": "mock_bloomberg",
                "type": "market_analysis",
                "content": "Financial services sector shows strong Q3 performance. Digital banking adoption up 45% YoY.",
                "confidence": 0.8
            },
            {
                "source": "mock_sec",
                "type": "regulatory_filing",
                "content": "Major banks report increased investment in fintech partnerships. Regulatory environment remains supportive.",
                "confidence": 0.85
            }
        ]
    
    async def _get_mock_technology_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock technology data."""
        await asyncio.sleep(0.1)
        
        return [
            {
                "source": "mock_techcrunch",
                "type": "industry_news",
                "content": "AI startup funding reaches $50B in 2025. Enterprise adoption of generative AI accelerating.",
                "confidence": 0.75
            },
            {
                "source": "mock_patent_db",
                "type": "patent_data",
                "content": "Patent filings for AI technologies increased 200% over past 3 years. Major players: Google, Microsoft, OpenAI.",
                "confidence": 0.9
            }
        ]
    
    async def _get_mock_general_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock general market data."""
        await asyncio.sleep(0.1)
        
        return [
            {
                "source": "mock_market_research",
                "type": "industry_report",
                "content": f"Market research indicates growing interest in topics related to: {query_text[:50]}...",
                "confidence": 0.6
            }
        ]
    
    async def _get_mock_market_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock market data."""
        await asyncio.sleep(0.1)
        
        return [
            {
                "source": "mock_market_data",
                "type": "financial_metrics",
                "content": "Market sentiment positive with 15% growth expected in related sectors. Volatility remains low.",
                "confidence": 0.7
            }
        ]
    
    async def _get_mock_news_data(self, query_text: str) -> List[Dict[str, Any]]:
        """Generate mock news data."""
        await asyncio.sleep(0.1)
        
        return [
            {
                "source": "mock_reuters",
                "type": "news_article",
                "content": f"Recent developments in market show positive trends related to query topic. Industry experts optimistic.",
                "confidence": 0.65
            }
        ]
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
