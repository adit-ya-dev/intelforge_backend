"""
Market Trend Data Models
Pydantic models for technology market trends
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, HttpUrl, validator
import uuid


class MarketTrendBase(BaseModel):
    """Base model for market trend"""
    technology_name: str = Field(..., min_length=1, max_length=200)
    
    # Categorization
    primary_domain_id: Optional[str] = None
    related_technologies: List[str] = Field(default_factory=list)
    
    # Market Data
    market_size_usd: Optional[int] = Field(None, ge=0)
    projected_market_size_usd: Optional[int] = Field(None, ge=0)
    projection_year: Optional[int] = Field(None, ge=2024, le=2050)
    cagr: Optional[float] = Field(None, ge=-100, le=1000, description="Compound Annual Growth Rate (%)")
    
    # Trend Analysis
    trend_direction: Optional[str] = Field(None, description="rising, stable, declining")
    trend_score: Optional[float] = Field(None, ge=0, le=100)
    hype_cycle_stage: Optional[str] = Field(
        None,
        description="innovation_trigger, peak_of_inflated_expectations, trough_of_disillusionment, slope_of_enlightenment, plateau_of_productivity"
    )
    
    # Maturity
    maturity_level: Optional[str] = Field(None, description="emerging, growing, mature, declining")
    trl_average: Optional[float] = Field(None, ge=1, le=9)
    
    # Data Source
    data_source: str = Field(..., description="gartner, forrester, idc, ai_analysis, etc.")
    source_url: Optional[HttpUrl] = None
    report_date: Optional[date] = None
    
    # Key Insights
    key_drivers: List[str] = Field(default_factory=list)
    key_challenges: List[str] = Field(default_factory=list)
    major_players: List[str] = Field(default_factory=list)
    emerging_applications: List[str] = Field(default_factory=list)
    
    # AI Analysis
    ai_summary: Optional[str] = Field(None, max_length=2000)
    investment_outlook: Optional[str] = Field(None, description="strong, moderate, weak")
    
    # Metadata
    confidence_score: Optional[float] = Field(None, ge=0, le=100, description="Confidence in the data")
    
    @validator('trend_direction')
    def validate_trend_direction(cls, v):
        """Validate trend direction"""
        if v and v not in ['rising', 'stable', 'declining']:
            raise ValueError("Trend direction must be rising, stable, or declining")
        return v
    
    @validator('maturity_level')
    def validate_maturity_level(cls, v):
        """Validate maturity level"""
        if v and v not in ['emerging', 'growing', 'mature', 'declining']:
            raise ValueError("Maturity level must be emerging, growing, mature, or declining")
        return v
    
    @validator('investment_outlook')
    def validate_investment_outlook(cls, v):
        """Validate investment outlook"""
        if v and v not in ['strong', 'moderate', 'weak']:
            raise ValueError("Investment outlook must be strong, moderate, or weak")
        return v


class MarketTrendCreate(MarketTrendBase):
    """Model for creating a new market trend"""
    pass


class MarketTrend(MarketTrendBase):
    """Complete market trend model with database fields"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    analysis_date: date = Field(default_factory=date.today)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "technology_name": "Generative AI",
                "market_size_usd": 40000000000,
                "projected_market_size_usd": 200000000000,
                "projection_year": 2030,
                "cagr": 32.5,
                "trend_direction": "rising",
                "maturity_level": "growing",
                "data_source": "gartner"
            }
        }


class MarketTrendResponse(BaseModel):
    """Model for API responses"""
    id: str
    technology_name: str
    primary_domain_id: Optional[str]
    market_size_usd: Optional[int]
    projected_market_size_usd: Optional[int]
    cagr: Optional[float]
    trend_direction: Optional[str]
    maturity_level: Optional[str]
    investment_outlook: Optional[str]
    analysis_date: date
    
    class Config:
        from_attributes = True