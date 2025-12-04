"""
AI Client Wrapper for IntelForge
Handles OpenAI and Anthropic API calls with error handling, retries, and cost tracking
"""

import json
import time
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

import openai
from anthropic import Anthropic
from openai import OpenAI

from config.settings import settings
from utils.logger import logger


class AIProvider(Enum):
    """AI Provider enumeration"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class AIModel(Enum):
    """AI Model enumeration"""
    GPT4 = "gpt-4"
    GPT4_TURBO = "gpt-4-turbo-preview"
    GPT35_TURBO = "gpt-3.5-turbo"
    CLAUDE_OPUS = "claude-3-opus-20240229"
    CLAUDE_SONNET = "claude-3-sonnet-20240229"
    CLAUDE_HAIKU = "claude-3-haiku-20240307"


class AIClient:
    """
    Unified AI client for OpenAI and Anthropic
    Handles API calls, error handling, retries, and cost tracking
    """
    
    # Approximate pricing per 1K tokens (as of 2024)
    PRICING = {
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo-preview": {"input": 0.01, "output": 0.03},
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
        "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
        "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
    }
    
    def __init__(self):
        """Initialize AI clients"""
        # Initialize OpenAI
        if settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            logger.info("✅ OpenAI client initialized")
        else:
            self.openai_client = None
            logger.warning("⚠️  OpenAI API key not found")
        
        # Initialize Anthropic
        if settings.ANTHROPIC_API_KEY:
            self.anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
            logger.info("✅ Anthropic client initialized")
        else:
            self.anthropic_client = None
            logger.warning("⚠️  Anthropic API key not found")
        
        # Track usage
        self.total_cost = 0.0
        self.call_count = 0
        self.error_count = 0
    
    def _estimate_tokens(self, text: str) -> int:
        """Rough token estimation (1 token ≈ 4 chars)"""
        return len(text) // 4
    
    def _calculate_cost(
        self, 
        model: str, 
        input_tokens: int, 
        output_tokens: int
    ) -> float:
        """Calculate API call cost"""
        if model not in self.PRICING:
            return 0.0
        
        pricing = self.PRICING[model]
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        
        return input_cost + output_cost
    
    def _parse_json_response(self, text: str) -> Optional[Dict]:
        """
        Extract and parse JSON from AI response
        Handles cases where AI wraps JSON in markdown code blocks
        """
        try:
            # Try direct parse first
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            if "```json" in text:
                json_str = text.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            elif "```" in text:
                json_str = text.split("```")[1].split("```")[0].strip()
                return json.loads(json_str)
            else:
                logger.error(f"Failed to parse JSON from response: {text[:200]}")
                return None
    
    def call_openai(
        self,
        messages: List[Dict[str, str]],
        model: str = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        response_format: Optional[str] = None
    ) -> Tuple[Optional[str], float]:
        """
        Call OpenAI API
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to settings.PRIMARY_AI_MODEL)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            response_format: 'json_object' for JSON mode
        
        Returns:
            Tuple of (response_text, cost)
        """
        if not self.openai_client:
            logger.error("OpenAI client not initialized")
            return None, 0.0
        
        model = model or settings.PRIMARY_AI_MODEL
        
        try:
            logger.debug(f"Calling OpenAI: {model}")
            
            # Prepare request
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            
            # Add JSON mode if requested (only for newer models)
            if response_format == "json_object" and "gpt-4" in model:
                request_params["response_format"] = {"type": "json_object"}
            
            # Make API call
            start_time = time.time()
            response = self.openai_client.chat.completions.create(**request_params)
            duration = time.time() - start_time
            
            # Extract response
            content = response.choices[0].message.content
            
            # Calculate cost
            input_tokens = response.usage.prompt_tokens
            output_tokens = response.usage.completion_tokens
            cost = self._calculate_cost(model, input_tokens, output_tokens)
            
            # Update tracking
            self.call_count += 1
            self.total_cost += cost
            
            logger.api_call("OpenAI", model, cost)
            logger.debug(
                f"OpenAI response: {input_tokens} input tokens, "
                f"{output_tokens} output tokens, {duration:.2f}s"
            )
            
            return content, cost
            
        except openai.RateLimitError as e:
            logger.error(f"OpenAI rate limit hit: {e}")
            self.error_count += 1
            return None, 0.0
        
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            self.error_count += 1
            return None, 0.0
        
        except Exception as e:
            logger.error(f"Unexpected error calling OpenAI: {e}", exc_info=True)
            self.error_count += 1
            return None, 0.0
    
    def call_anthropic(
        self,
        messages: List[Dict[str, str]],
        model: str = None,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        system: Optional[str] = None
    ) -> Tuple[Optional[str], float]:
        """
        Call Anthropic Claude API
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to settings.FALLBACK_AI_MODEL)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            system: System prompt (optional)
        
        Returns:
            Tuple of (response_text, cost)
        """
        if not self.anthropic_client:
            logger.error("Anthropic client not initialized")
            return None, 0.0
        
        model = model or settings.FALLBACK_AI_MODEL
        
        try:
            logger.debug(f"Calling Anthropic: {model}")
            
            # Prepare request
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            
            if system:
                request_params["system"] = system
            
            # Make API call
            start_time = time.time()
            response = self.anthropic_client.messages.create(**request_params)
            duration = time.time() - start_time
            
            # Extract response
            content = response.content[0].text
            
            # Calculate cost
            input_tokens = response.usage.input_tokens
            output_tokens = response.usage.output_tokens
            cost = self._calculate_cost(model, input_tokens, output_tokens)
            
            # Update tracking
            self.call_count += 1
            self.total_cost += cost
            
            logger.api_call("Anthropic", model, cost)
            logger.debug(
                f"Anthropic response: {input_tokens} input tokens, "
                f"{output_tokens} output tokens, {duration:.2f}s"
            )
            
            return content, cost
            
        except Exception as e:
            logger.error(f"Error calling Anthropic: {e}", exc_info=True)
            self.error_count += 1
            return None, 0.0
    
    def classify_technology(
        self,
        title: str,
        abstract: str,
        use_fallback: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Classify a paper/patent into technology domains using AI
        
        Args:
            title: Title of paper/patent
            abstract: Abstract/description
            use_fallback: Use cheaper model if True
        
        Returns:
            Dict with classification results or None if failed
        """
        # Prepare prompt
        domains_str = ", ".join(settings.TECHNOLOGY_DOMAINS)
        
        prompt = f"""Analyze the following research paper/patent and provide detailed classification.

Title: {title}

Abstract: {abstract}

Provide the following in JSON format:
{{
    "primary_domain": "one of: {domains_str}",
    "secondary_domains": ["list of additional relevant domains if any (max 2)"],
    "keywords": ["5-10 technical keywords"],
    "trl_level": <integer 1-9 representing Technology Readiness Level>,
    "impact_score": <integer 0-100 representing potential impact>,
    "summary": "concise 2-sentence summary",
    "key_findings": ["3-5 key findings or innovations"],
    "related_technologies": ["related technology areas"]
}}

Guidelines:
- TRL Level: 1=Basic research, 3=Proof of concept, 5=Lab validation, 7=Prototype, 9=Commercial
- Impact Score: Consider novelty, applicability, and potential disruption
- Be precise and technical
- Only respond with valid JSON, no additional text

JSON Response:"""
        
        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]
        
        # Try primary model first
        if not use_fallback:
            response, cost = self.call_openai(
                messages=messages,
                model=settings.PRIMARY_AI_MODEL,
                temperature=0.3,
                max_tokens=1500,
                response_format="json_object"
            )
            
            if response:
                parsed = self._parse_json_response(response)
                if parsed:
                    return parsed
        
        # Fallback to Anthropic
        logger.info("Using fallback AI model (Anthropic)")
        response, cost = self.call_anthropic(
            messages=messages,
            model=settings.FALLBACK_AI_MODEL,
            temperature=0.3,
            max_tokens=1500
        )
        
        if response:
            return self._parse_json_response(response)
        
        return None
    
    def generate_summary(
        self,
        text: str,
        max_length: int = 200,
        use_cheap_model: bool = True
    ) -> Optional[str]:
        """
        Generate a concise summary of text
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary in words
            use_cheap_model: Use cheaper model for simple task
        
        Returns:
            Summary string or None if failed
        """
        prompt = f"""Provide a concise summary of the following text in {max_length} words or less.
Focus on key technical points and innovations.

Text: {text}

Summary:"""
        
        messages = [{"role": "user", "content": prompt}]
        
        model = settings.CHEAP_AI_MODEL if use_cheap_model else settings.PRIMARY_AI_MODEL
        
        response, cost = self.call_openai(
            messages=messages,
            model=model,
            temperature=0.3,
            max_tokens=300
        )
        
        return response.strip() if response else None
    
    def extract_keywords(
        self,
        title: str,
        abstract: str,
        max_keywords: int = 10
    ) -> List[str]:
        """
        Extract technical keywords from text
        
        Args:
            title: Title
            abstract: Abstract
            max_keywords: Maximum number of keywords
        
        Returns:
            List of keywords
        """
        prompt = f"""Extract {max_keywords} technical keywords from this paper/patent.

Title: {title}
Abstract: {abstract}

Provide ONLY a JSON array of keywords, nothing else:
["keyword1", "keyword2", ...]"""
        
        messages = [{"role": "user", "content": prompt}]
        
        response, cost = self.call_openai(
            messages=messages,
            model=settings.CHEAP_AI_MODEL,
            temperature=0.2,
            max_tokens=200
        )
        
        if response:
            try:
                keywords = self._parse_json_response(response)
                if isinstance(keywords, list):
                    return keywords[:max_keywords]
            except:
                pass
        
        return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get usage statistics"""
        return {
            "total_calls": self.call_count,
            "total_cost_usd": round(self.total_cost, 4),
            "error_count": self.error_count,
            "success_rate": round((self.call_count - self.error_count) / max(self.call_count, 1) * 100, 2)
        }
    
    def reset_stats(self):
        """Reset usage statistics"""
        self.total_cost = 0.0
        self.call_count = 0
        self.error_count = 0
        logger.info("AI client statistics reset")


# Create global AI client instance
ai_client = AIClient()


__all__ = ["ai_client", "AIClient", "AIProvider", "AIModel"]