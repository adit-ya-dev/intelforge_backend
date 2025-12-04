"""
Configuration Management for IntelForge Backend
Loads environment variables and provides centralized settings
"""

import os
from typing import List, Optional
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class Settings:
    """Central configuration class for the application"""
    
    # ============================================
    # PROJECT INFO
    # ============================================
    PROJECT_NAME: str = "IntelForge"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "AI-Powered Technology Intelligence Platform"
    
    # ============================================
    # AI API KEYS
    # ============================================
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    
    # AI Model Configuration
    PRIMARY_AI_MODEL: str = os.getenv("PRIMARY_AI_MODEL", "gpt-4")
    FALLBACK_AI_MODEL: str = os.getenv("FALLBACK_AI_MODEL", "claude-3-sonnet-20240229")
    CHEAP_AI_MODEL: str = os.getenv("CHEAP_AI_MODEL", "gpt-3.5-turbo")
    
    # ============================================
    # SUPABASE CONFIGURATION
    # ============================================
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    SUPABASE_SERVICE_KEY: str = os.getenv("SUPABASE_SERVICE_KEY", "")
    
    # ============================================
    # SCHEDULER CONFIGURATION
    # ============================================
    SCRAPING_INTERVAL_MINUTES: int = int(os.getenv("SCRAPING_INTERVAL_MINUTES", "5"))
    ENABLE_SCHEDULER: bool = os.getenv("ENABLE_SCHEDULER", "true").lower() == "true"
    
    # ============================================
    # DATA SOURCE API KEYS (Optional)
    # ============================================
    SEMANTIC_SCHOLAR_API_KEY: Optional[str] = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
    IEEE_API_KEY: Optional[str] = os.getenv("IEEE_API_KEY")
    CRUNCHBASE_API_KEY: Optional[str] = os.getenv("CRUNCHBASE_API_KEY")
    
    # ============================================
    # LOGGING CONFIGURATION
    # ============================================
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "logs/intelforge.log")
    LOG_TO_CONSOLE: bool = os.getenv("LOG_TO_CONSOLE", "true").lower() == "true"
    LOG_TO_FILE: bool = os.getenv("LOG_TO_FILE", "true").lower() == "true"
    
    # ============================================
    # RATE LIMITING
    # ============================================
    MAX_OPENAI_CALLS_PER_HOUR: int = int(os.getenv("MAX_OPENAI_CALLS_PER_HOUR", "100"))
    MAX_ANTHROPIC_CALLS_PER_HOUR: int = int(os.getenv("MAX_ANTHROPIC_CALLS_PER_HOUR", "50"))
    MAX_WEB_REQUESTS_PER_MINUTE: int = int(os.getenv("MAX_WEB_REQUESTS_PER_MINUTE", "30"))
    
    # ArXiv specific
    ARXIV_DELAY_SECONDS: float = 3.0  # 1 request per 3 seconds
    
    # Semantic Scholar
    SEMANTIC_SCHOLAR_REQUESTS_PER_5MIN: int = 100
    
    # ============================================
    # DATA SOURCE TOGGLES
    # ============================================
    ENABLE_ARXIV: bool = os.getenv("ENABLE_ARXIV", "true").lower() == "true"
    ENABLE_SEMANTIC_SCHOLAR: bool = os.getenv("ENABLE_SEMANTIC_SCHOLAR", "true").lower() == "true"
    ENABLE_IEEE: bool = os.getenv("ENABLE_IEEE", "false").lower() == "true"
    ENABLE_GOOGLE_PATENTS: bool = os.getenv("ENABLE_GOOGLE_PATENTS", "true").lower() == "true"
    ENABLE_PUBMED: bool = os.getenv("ENABLE_PUBMED", "true").lower() == "true"
    ENABLE_LENS_PATENTS: bool = os.getenv("ENABLE_LENS_PATENTS", "true").lower() == "true"
    ENABLE_STARTUPS: bool = os.getenv("ENABLE_STARTUPS", "true").lower() == "true"
    
    # ============================================
    # SCRAPING CONFIGURATION
    # ============================================
    CHECK_DUPLICATES: bool = os.getenv("CHECK_DUPLICATES", "true").lower() == "true"
    SIMILARITY_THRESHOLD: float = float(os.getenv("SIMILARITY_THRESHOLD", "0.85"))
    MAX_RESULTS_PER_SOURCE: int = int(os.getenv("MAX_RESULTS_PER_SOURCE", "50"))
    LOOKBACK_HOURS: int = int(os.getenv("LOOKBACK_HOURS", "24"))  # How far back to check for new content
    
    # ============================================
    # WEB SCRAPING CONFIGURATION
    # ============================================
    USER_AGENT: str = "IntelForge-Bot/1.0 (Technology Intelligence Platform; +https://intelforge.com)"
    REQUEST_TIMEOUT: int = 30  # seconds
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 5  # seconds
    
    # ============================================
    # TECHNOLOGY DOMAINS (must match database)
    # ============================================
    TECHNOLOGY_DOMAINS: List[str] = [
        "Artificial Intelligence",
        "Biotechnology",
        "Quantum Computing",
        "Robotics",
        "Space Technology",
        "Cybersecurity",
        "Nanotechnology",
        "Energy",
        "Advanced Materials",
        "5G & Telecommunications"
    ]
    
    # ============================================
    # AI CLASSIFICATION PROMPTS
    # ============================================
    CLASSIFICATION_PROMPT_TEMPLATE: str = """
    Analyze the following research paper/patent and provide detailed classification:
    
    Title: {title}
    Abstract: {abstract}
    
    Provide the following in JSON format:
    {{
        "primary_domain": "one of: {domains}",
        "secondary_domains": ["list of additional relevant domains if any"],
        "keywords": ["5-10 technical keywords"],
        "trl_level": <integer 1-9 representing Technology Readiness Level>,
        "impact_score": <integer 0-100 representing potential impact>,
        "summary": "concise 2-sentence summary",
        "key_findings": ["3-5 key findings or innovations"],
        "related_technologies": ["related technology areas"]
    }}
    
    Be precise and technical. Only respond with valid JSON.
    """
    
    # ============================================
    # PATHS
    # ============================================
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    LOGS_DIR: Path = BASE_DIR / "logs"
    TEMP_DIR: Path = BASE_DIR / "temp"
    
    # Create directories if they don't exist
    LOGS_DIR.mkdir(exist_ok=True)
    TEMP_DIR.mkdir(exist_ok=True)
    
    # ============================================
    # VALIDATION
    # ============================================
    @classmethod
    def validate(cls) -> bool:
        """Validate critical configuration settings"""
        errors = []
        
        # Check AI API Keys
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is not set")
        if not cls.ANTHROPIC_API_KEY:
            errors.append("ANTHROPIC_API_KEY is not set")
        
        # Check Supabase
        if not cls.SUPABASE_URL:
            errors.append("SUPABASE_URL is not set")
        if not cls.SUPABASE_KEY:
            errors.append("SUPABASE_KEY is not set")
        
        if errors:
            print("❌ Configuration Errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        print("✅ Configuration validated successfully")
        return True
    
    @classmethod
    def display(cls) -> None:
        """Display current configuration (sanitized)"""
        print("=" * 60)
        print(f"🚀 {cls.PROJECT_NAME} v{cls.VERSION}")
        print("=" * 60)
        print(f"AI Model (Primary): {cls.PRIMARY_AI_MODEL}")
        print(f"AI Model (Fallback): {cls.FALLBACK_AI_MODEL}")
        print(f"Supabase URL: {cls.SUPABASE_URL[:30]}..." if cls.SUPABASE_URL else "Not set")
        print(f"Scheduler Enabled: {cls.ENABLE_SCHEDULER}")
        print(f"Scraping Interval: {cls.SCRAPING_INTERVAL_MINUTES} minutes")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print("\n📊 Enabled Data Sources:")
        print(f"  - arXiv: {cls.ENABLE_ARXIV}")
        print(f"  - Semantic Scholar: {cls.ENABLE_SEMANTIC_SCHOLAR}")
        print(f"  - PubMed: {cls.ENABLE_PUBMED}")
        print(f"  - Google Patents: {cls.ENABLE_GOOGLE_PATENTS}")
        print(f"  - Lens Patents: {cls.ENABLE_LENS_PATENTS}")
        print(f"  - Startups: {cls.ENABLE_STARTUPS}")
        print("=" * 60)


# Create singleton instance
settings = Settings()


# Export for easy import
__all__ = ["settings", "Settings"]