"""
Startup Data Models
Pydantic models for startup company data validation and serialization
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, HttpUrl, validator
import uuid


class StartupBase(BaseModel):
    """Base model for startup"""
    name: str = Field(..., min_length=1, max_length=200)
    website: Optional[HttpUrl] = None
    description: Optional[str] = Field(None, max_length=5000)
    
    # Categorization
    primary_domain_id: Optional[str] = None
    secondary_domains: List[str] = Field(default_factory=list)
    technology_focus: List[str] = Field(default_factory=list)
    
    # Company Info
    founded_date: Optional[date] = None
    headquarters_location: Optional[str] = Field(None, max_length=200)
    headquarters_country: Optional[str] = Field(None, max_length=100)
    employee_count_range: Optional[str] = Field(None, description="1-10, 11-50, 51-200, etc.")
    
    # Founders
    founders: List[str] = Field(default_factory=list)
    ceo_name: Optional[str] = Field(None, max_length=200)
    
    # Funding
    total_funding_usd: Optional[int] = Field(None, ge=0)
    latest_funding_round: Optional[str] = Field(None, description="seed, series_a, series_b, etc.")
    latest_funding_date: Optional[date] = None
    latest_funding_amount_usd: Optional[int] = Field(None, ge=0)
    investors: List[str] = Field(default_factory=list)
    valuation_usd: Optional[int] = Field(None, ge=0)
    
    # Products/Services
    products: List[str] = Field(default_factory=list)
    key_technologies: List[str] = Field(default_factory=list)
    target_market: Optional[str] = Field(None, max_length=500)
    
    # Source
    source: str = Field(..., description="Source (product_hunt, crunchbase, etc.)")
    source_url: Optional[HttpUrl] = None
    
    # Metrics
    growth_score: Optional[float] = Field(None, ge=0, le=100)
    innovation_score: Optional[float] = Field(None, ge=0, le=100)
    market_potential: Optional[str] = Field(None, description="low, medium, high, very_high")
    
    # AI Analysis
    ai_summary: Optional[str] = Field(None, max_length=2000)
    competitive_advantages: List[str] = Field(default_factory=list)
    potential_risks: List[str] = Field(default_factory=list)
    
    @validator('employee_count_range')
    def validate_employee_range(cls, v):
        """Validate employee count range"""
        valid_ranges = ['1-10', '11-50', '51-200', '201-500', '501-1000', '1000+']
        if v and v not in valid_ranges:
            raise ValueError(f"Employee range must be one of: {', '.join(valid_ranges)}")
        return v
    
    @validator('latest_funding_round')
    def validate_funding_round(cls, v):
        """Validate funding round"""
        valid_rounds = ['pre_seed', 'seed', 'series_a', 'series_b', 'series_c', 'series_d', 'ipo', 'acquired']
        if v and v not in valid_rounds:
            raise ValueError(f"Funding round must be one of: {', '.join(valid_rounds)}")
        return v
    
    @validator('market_potential')
    def validate_market_potential(cls, v):
        """Validate market potential"""
        if v and v not in ['low', 'medium', 'high', 'very_high']:
            raise ValueError("Market potential must be low, medium, high, or very_high")
        return v


class StartupCreate(StartupBase):
    """Model for creating a new startup"""
    pass


class Startup(StartupBase):
    """Complete startup model with database fields"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    is_active: bool = True
    last_funding_update: Optional[datetime] = None
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "name": "OpenAI",
                "website": "https://openai.com",
                "description": "AI research and deployment company",
                "founded_date": "2015-12-11",
                "headquarters_country": "United States",
                "total_funding_usd": 11300000000,
                "latest_funding_round": "series_c",
                "technology_focus": ["AI", "Machine Learning", "NLP"],
                "innovation_score": 98
            }
        }


class StartupResponse(BaseModel):
    """Model for API responses"""
    id: str
    name: str
    website: Optional[str]
    description: Optional[str]
    primary_domain_id: Optional[str]
    technology_focus: List[str]
    total_funding_usd: Optional[int]
    latest_funding_round: Optional[str]
    headquarters_country: Optional[str]
    innovation_score: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True