"""Data models for IntelForge"""

from .research_paper import ResearchPaper, ResearchPaperCreate, ResearchPaperResponse
from .patent import Patent, PatentCreate, PatentResponse
from .startup import Startup, StartupCreate, StartupResponse
from .market_trend import MarketTrend, MarketTrendCreate, MarketTrendResponse
from .technology_domain import TechnologyDomain
from .scraping_job import ScrapingJob, ScrapingJobCreate, ScrapingJobUpdate

__all__ = [
    # Research Papers
    "ResearchPaper",
    "ResearchPaperCreate",
    "ResearchPaperResponse",
    
    # Patents
    "Patent",
    "PatentCreate",
    "PatentResponse",
    
    # Startups
    "Startup",
    "StartupCreate",
    "StartupResponse",
    
    # Market Trends
    "MarketTrend",
    "MarketTrendCreate",
    "MarketTrendResponse",
    
    # Technology Domain
    "TechnologyDomain",
    
    # Scraping Job
    "ScrapingJob",
    "ScrapingJobCreate",
    "ScrapingJobUpdate",
]