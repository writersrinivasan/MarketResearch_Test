"""
LLM Integrator Service - Manages multiple LLM connections with intelligent routing
"""
import asyncio
import time
from typing import Dict, Any, List, Optional
import structlog
import openai
from openai import AsyncOpenAI

from src.core.config import get_settings
from src.core.exceptions import LLMError

logger = structlog.get_logger(__name__)


class LLMProvider:
    """Base class for LLM providers."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
    
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate response from LLM."""
        raise NotImplementedError


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider implementation."""
    
    def __init__(self):
        super().__init__("openai")
        settings = get_settings()
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            organization=settings.openai_organization
        )
        self.models = {
            "gpt-4-turbo": {
                "name": "gpt-4-turbo-preview",
                "max_tokens": 4096,
                "cost_per_input_token": 0.01 / 1000,
                "cost_per_output_token": 0.03 / 1000
            },
            "gpt-3.5-turbo": {
                "name": "gpt-3.5-turbo",
                "max_tokens": 4096,
                "cost_per_input_token": 0.0015 / 1000,
                "cost_per_output_token": 0.002 / 1000
            }
        }
    
    async def generate(
        self,
        prompt: str,
        model: str = "gpt-4-turbo",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate response using OpenAI API."""
        try:
            start_time = time.time()
            
            model_config = self.models.get(model, self.models["gpt-4-turbo"])
            
            response = await self.client.chat.completions.create(
                model=model_config["name"],
                messages=[
                    {"role": "system", "content": "You are a professional market research analyst."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=min(max_tokens, model_config["max_tokens"])
            )
            
            response_time = time.time() - start_time
            
            # Calculate token usage and cost
            usage = response.usage
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            
            cost = (
                input_tokens * model_config["cost_per_input_token"] +
                output_tokens * model_config["cost_per_output_token"]
            )
            
            return {
                "provider": self.provider_name,
                "model": model,
                "content": response.choices[0].message.content,
                "tokens_input": input_tokens,
                "tokens_output": output_tokens,
                "tokens_total": input_tokens + output_tokens,
                "response_time": response_time,
                "cost_estimate": cost,
                "confidence_score": 0.8  # Default confidence for OpenAI
            }
            
        except Exception as e:
            logger.error("OpenAI API error", model=model, error=str(e))
            raise LLMError(f"OpenAI API failed: {str(e)}", self.provider_name)


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider implementation."""
    
    def __init__(self):
        super().__init__("anthropic")
        settings = get_settings()
        try:
            import anthropic
            self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        except ImportError:
            logger.warning("Anthropic library not installed, falling back to mock")
            self.client = None
        
        self.models = {
            "claude-3-opus": {
                "name": "claude-3-opus-20240229",
                "max_tokens": 4096,
                "cost_per_input_token": 0.015 / 1000,
                "cost_per_output_token": 0.075 / 1000
            },
            "claude-3-sonnet": {
                "name": "claude-3-sonnet-20240229", 
                "max_tokens": 4096,
                "cost_per_input_token": 0.003 / 1000,
                "cost_per_output_token": 0.015 / 1000
            },
            "claude-3-haiku": {
                "name": "claude-3-haiku-20240307",
                "max_tokens": 4096,
                "cost_per_input_token": 0.00025 / 1000,
                "cost_per_output_token": 0.00125 / 1000
            }
        }
    
    async def generate(
        self,
        prompt: str,
        model: str = "claude-3-sonnet",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate response using Anthropic Claude API."""
        if not self.client:
            # Fall back to mock if client not available
            return await MockLLMProvider("anthropic").generate(prompt, model, **kwargs)
        
        try:
            start_time = time.time()
            
            model_config = self.models.get(model, self.models["claude-3-sonnet"])
            
            response = await self.client.messages.create(
                model=model_config["name"],
                max_tokens=min(max_tokens, model_config["max_tokens"]),
                temperature=temperature,
                system="You are a professional market research analyst with deep expertise across industries.",
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_time = time.time() - start_time
            
            # Calculate token usage and cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            
            cost = (
                input_tokens * model_config["cost_per_input_token"] +
                output_tokens * model_config["cost_per_output_token"]
            )
            
            return {
                "provider": self.provider_name,
                "model": model,
                "content": response.content[0].text,
                "tokens_input": input_tokens,
                "tokens_output": output_tokens,
                "tokens_total": input_tokens + output_tokens,
                "response_time": response_time,
                "cost_estimate": cost,
                "confidence_score": 0.85  # Claude typically provides high-quality responses
            }
            
        except Exception as e:
            logger.error("Anthropic API error", model=model, error=str(e))
            raise LLMError(f"Anthropic API failed: {str(e)}", self.provider_name)


class GoogleProvider(LLMProvider):
    """Google Gemini provider implementation."""
    
    def __init__(self):
        super().__init__("google")
        settings = get_settings()
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.google_api_key)
            self.genai = genai
        except ImportError:
            logger.warning("Google AI library not installed, falling back to mock")
            self.genai = None
        
        self.models = {
            "gemini-pro": {
                "name": "gemini-pro",
                "max_tokens": 8192,
                "cost_per_input_token": 0.0005 / 1000,
                "cost_per_output_token": 0.0015 / 1000
            },
            "gemini-pro-vision": {
                "name": "gemini-pro-vision",
                "max_tokens": 4096,
                "cost_per_input_token": 0.0025 / 1000,
                "cost_per_output_token": 0.01 / 1000
            }
        }
    
    async def generate(
        self,
        prompt: str,
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate response using Google Gemini API."""
        if not self.genai:
            # Fall back to mock if client not available
            return await MockLLMProvider("google").generate(prompt, model, **kwargs)
        
        try:
            start_time = time.time()
            
            model_config = self.models.get(model, self.models["gemini-pro"])
            gemini_model = self.genai.GenerativeModel(model_config["name"])
            
            # Configure generation parameters
            generation_config = self.genai.types.GenerationConfig(
                temperature=temperature,
                max_output_tokens=min(max_tokens, model_config["max_tokens"])
            )
            
            response = await gemini_model.generate_content_async(
                prompt,
                generation_config=generation_config
            )
            
            response_time = time.time() - start_time
            
            # Estimate token usage (Google doesn't always provide exact counts)
            estimated_input_tokens = len(prompt.split()) * 1.3  # Rough estimation
            estimated_output_tokens = len(response.text.split()) * 1.3
            
            cost = (
                estimated_input_tokens * model_config["cost_per_input_token"] +
                estimated_output_tokens * model_config["cost_per_output_token"]
            )
            
            return {
                "provider": self.provider_name,
                "model": model,
                "content": response.text,
                "tokens_input": int(estimated_input_tokens),
                "tokens_output": int(estimated_output_tokens),
                "tokens_total": int(estimated_input_tokens + estimated_output_tokens),
                "response_time": response_time,
                "cost_estimate": cost,
                "confidence_score": 0.8  # Good quality from Gemini
            }
            
        except Exception as e:
            logger.error("Google Gemini API error", model=model, error=str(e))
            raise LLMError(f"Google Gemini API failed: {str(e)}", self.provider_name)


class PerplexityProvider(LLMProvider):
    """Perplexity AI provider implementation."""
    
    def __init__(self):
        super().__init__("perplexity")
        settings = get_settings()
        try:
            # Perplexity uses OpenAI-compatible API
            self.client = AsyncOpenAI(
                api_key=settings.perplexity_api_key,
                base_url="https://api.perplexity.ai"
            )
        except Exception:
            logger.warning("Perplexity API not configured, falling back to mock")
            self.client = None
        
        self.models = {
            "llama-3-sonar-large": {
                "name": "llama-3-sonar-large-32k-online",
                "max_tokens": 8192,
                "cost_per_input_token": 0.001 / 1000,
                "cost_per_output_token": 0.001 / 1000
            },
            "llama-3-sonar-small": {
                "name": "llama-3-sonar-small-32k-online",
                "max_tokens": 8192,
                "cost_per_input_token": 0.0002 / 1000,
                "cost_per_output_token": 0.0002 / 1000
            }
        }
    
    async def generate(
        self,
        prompt: str,
        model: str = "llama-3-sonar-large",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate response using Perplexity API."""
        if not self.client:
            # Fall back to mock if client not available
            return await MockLLMProvider("perplexity").generate(prompt, model, **kwargs)
        
        try:
            start_time = time.time()
            
            model_config = self.models.get(model, self.models["llama-3-sonar-large"])
            
            response = await self.client.chat.completions.create(
                model=model_config["name"],
                messages=[
                    {"role": "system", "content": "You are a market research expert with real-time access to current information."},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=min(max_tokens, model_config["max_tokens"])
            )
            
            response_time = time.time() - start_time
            
            # Calculate token usage and cost
            usage = response.usage
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            
            cost = (
                input_tokens * model_config["cost_per_input_token"] +
                output_tokens * model_config["cost_per_output_token"]
            )
            
            return {
                "provider": self.provider_name,
                "model": model,
                "content": response.choices[0].message.content,
                "tokens_input": input_tokens,
                "tokens_output": output_tokens,
                "tokens_total": input_tokens + output_tokens,
                "response_time": response_time,
                "cost_estimate": cost,
                "confidence_score": 0.9  # Perplexity provides high-quality, up-to-date responses
            }
            
        except Exception as e:
            logger.error("Perplexity API error", model=model, error=str(e))
            raise LLMError(f"Perplexity API failed: {str(e)}", self.provider_name)


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for development/testing when API keys are not available."""
    
    def __init__(self, provider_name: str = "mock"):
        super().__init__(provider_name)
    
    async def generate(
        self,
        prompt: str,
        model: str = "mock-model",
        **kwargs
    ) -> Dict[str, Any]:
        """Generate mock response for development."""
        # Simulate processing time
        await asyncio.sleep(0.5)
        
        # Generate mock response based on prompt content
        if "dental" in prompt.lower():
            content = """
            # Dental Implants Market Analysis

            ## Executive Summary
            The dental implants market is experiencing strong growth driven by aging populations and technological advances.

            ## Key Findings
            - Market size projected to reach $6.8B by 2025
            - Growth rate: 12.5% CAGR
            - Key technologies: AI-guided placement, 3D printing
            - Major players: Straumann, Nobel Biocare, Dentsply Sirona

            ## Growth Drivers
            1. Aging demographic increasing demand
            2. Rising awareness of oral health
            3. Technological improvements in implant materials
            4. Minimally invasive procedures

            *Note: This is a mock response for development purposes.*
            """
        else:
            content = f"""
            # Market Research Analysis

            ## Executive Summary
            Based on your query about "{prompt[:100]}...", here are the key insights:

            ## Key Findings
            - Market shows positive growth trends
            - Multiple factors influencing development
            - Competitive landscape evolving rapidly
            - Regulatory environment stable

            ## Recommendations
            1. Monitor competitive developments
            2. Focus on innovation and differentiation
            3. Consider market expansion opportunities
            4. Maintain regulatory compliance

            *Note: This is a mock response for development purposes.*
            """
        
        return {
            "provider": self.provider_name,
            "model": model,
            "content": content.strip(),
            "tokens_input": len(prompt.split()) * 1.3,  # Rough token estimate
            "tokens_output": len(content.split()) * 1.3,
            "tokens_total": (len(prompt) + len(content)) * 1.3 / 4,  # ~4 chars per token
            "response_time": 0.5,
            "cost_estimate": 0.01,  # Mock cost
            "confidence_score": 0.7
        }


class LLMIntegrator:
    """Service for integrating and managing multiple LLM providers."""
    
    def __init__(self):
        settings = get_settings()
        self.providers = {}
        
        # Initialize available providers
        if settings.openai_api_key:
            self.providers["openai"] = OpenAIProvider()
            logger.info("OpenAI provider initialized")
        else:
            logger.warning("OpenAI API key not found, using mock provider")
            self.providers["openai"] = MockLLMProvider("openai-mock")
        
        # Anthropic Claude
        if settings.anthropic_api_key:
            self.providers["anthropic"] = AnthropicProvider()
            logger.info("Anthropic provider initialized")
        else:
            logger.warning("Anthropic API key not found, using mock provider")
            self.providers["anthropic"] = MockLLMProvider("anthropic-mock")
        
        # Google Gemini
        if settings.google_api_key:
            self.providers["google"] = GoogleProvider()
            logger.info("Google provider initialized")
        else:
            logger.warning("Google API key not found, using mock provider")
            self.providers["google"] = MockLLMProvider("google-mock")
        
        # Perplexity AI
        if settings.perplexity_api_key:
            self.providers["perplexity"] = PerplexityProvider()
            logger.info("Perplexity provider initialized")
        else:
            logger.warning("Perplexity API key not found, using mock provider")
            self.providers["perplexity"] = MockLLMProvider("perplexity-mock")
        
        self.default_provider = "openai"
        self.fallback_order = ["openai", "anthropic", "perplexity", "google"]
    
    async def process_with_multiple_models(
        self,
        query_text: str,
        domain_config: Dict[str, Any],
        retrieved_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Process query with multiple LLM models for consensus."""
        
        # Build context-aware prompt
        context_prompt = self._build_context_prompt(
            query_text, domain_config, retrieved_data
        )
        
        logger.info(
            "Processing with multiple LLMs",
            providers_available=list(self.providers.keys()),
            context_length=len(context_prompt)
        )
        
        # For Phase 1, use primary provider only
        # In later phases, we'll implement parallel processing
        primary_provider = self.providers[self.default_provider]
        
        try:
            response = await primary_provider.generate(
                prompt=context_prompt,
                model="gpt-4-turbo" if "openai" in self.default_provider else "default",
                temperature=0.3,  # Lower temperature for factual content
                max_tokens=2000
            )
            
            return [response]
            
        except Exception as e:
            logger.error("Primary LLM provider failed, trying fallback", error=str(e))
            
            # Try fallback providers
            for provider_name in self.fallback_order[1:]:
                if provider_name in self.providers:
                    try:
                        provider = self.providers[provider_name]
                        response = await provider.generate(
                            prompt=context_prompt,
                            temperature=0.3,
                            max_tokens=2000
                        )
                        return [response]
                    except Exception as fallback_error:
                        logger.error(f"Fallback provider {provider_name} failed", error=str(fallback_error))
                        continue
            
            raise LLMError("All LLM providers failed", "all_providers")
    
    def _build_context_prompt(
        self,
        query_text: str,
        domain_config: Dict[str, Any],
        retrieved_data: List[Dict[str, Any]]
    ) -> str:
        """Build a context-aware prompt for LLM processing."""
        
        domain = domain_config.get("domain", "general")
        sub_domain = domain_config.get("sub_domain", "")
        
        # Start with domain-specific system context
        context_parts = [
            f"You are a professional market research analyst specializing in {domain}",
            f"{'with expertise in ' + sub_domain if sub_domain else ''}.",
            "",
            f"RESEARCH QUERY: {query_text}",
            "",
            "CONTEXT AND DATA:"
        ]
        
        # Add retrieved data context
        if retrieved_data:
            for i, data_item in enumerate(retrieved_data[:5]):  # Limit to top 5 sources
                source_name = data_item.get("source", f"Source {i+1}")
                content = data_item.get("content", "")
                context_parts.append(f"- {source_name}: {content[:200]}...")
        else:
            context_parts.append("- No specific external data retrieved for this query")
        
        context_parts.extend([
            "",
            "INSTRUCTIONS:",
            "1. Provide a comprehensive market research analysis",
            "2. Structure your response with clear headings",
            "3. Include quantitative data where available",
            "4. Cite sources when referencing specific data",
            "5. Highlight key insights and actionable recommendations",
            "6. Indicate confidence level for major claims",
            "",
            "Please provide your analysis in markdown format:"
        ])
        
        return "\n".join(context_parts)
    
    def get_provider_status(self) -> Dict[str, Any]:
        """Get status of all LLM providers."""
        return {
            "providers": list(self.providers.keys()),
            "default_provider": self.default_provider,
            "fallback_order": self.fallback_order
        }
    
    async def test_provider(self, provider_name: str) -> Dict[str, Any]:
        """Test a specific LLM provider."""
        if provider_name not in self.providers:
            return {"status": "error", "message": "Provider not found"}
        
        try:
            provider = self.providers[provider_name]
            test_response = await provider.generate(
                "Test query: What is market research?",
                max_tokens=100
            )
            
            return {
                "status": "success",
                "provider": provider_name,
                "response_time": test_response.get("response_time", 0),
                "tokens_used": test_response.get("tokens_total", 0)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "provider": provider_name,
                "error": str(e)
            }
