"""
Patent Data Models
Pydantic models for patent data validation and serialization
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, HttpUrl, validator
import uuid


class PatentBase(BaseModel):
    """Base model for patent"""
    patent_number: str = Field(..., min_length=1, max_length=100)
    title: str = Field(..., min_length=1, max_length=1000)
    inventors: List[str] = Field(default_factory=list)
    assignee: Optional[str] = Field(None, max_length=500)
    assignee_country: Optional[str] = Field(None, max_length=100)
    
    filing_date: Optional[date] = None
    publication_date: Optional[date] = None
    grant_date: Optional[date] = None
    
    abstract: Optional[str] = Field(None, max_length=10000)
    claims: Optional[str] = Field(None, max_length=50000)
    description: Optional[str] = Field(None, max_length=100000)
    
    # Categorization
    primary_domain_id: Optional[str] = None
    secondary_domains: List[str] = Field(default_factory=list)
    technology_keywords: List[str] = Field(default_factory=list)
    
    # Classification
    ipc_classification: List[str] = Field(default_factory=list)
    cpc_classification: List[str] = Field(default_factory=list)
    
    # Source
    country: str = Field(..., description="Patent country code (US, IN, EP, etc.)")
    source: str = Field(..., description="Source (google_patents, lens, uspto, etc.)")
    source_url: Optional[HttpUrl] = None
    pdf_url: Optional[HttpUrl] = None
    
    # Metrics
    citations_count: int = Field(default=0, ge=0)
    family_size: Optional[int] = Field(None, ge=0)
    impact_score: Optional[float] = Field(None, ge=0, le=100)
    
    # AI Analysis
    ai_summary: Optional[str] = Field(None, max_length=2000)
    innovation_level: Optional[str] = Field(None, description="incremental, significant, breakthrough")
    commercial_potential: Optional[str] = Field(None, description="low, medium, high")
    related_technologies: List[str] = Field(default_factory=list)
    
    @validator('innovation_level')
    def validate_innovation_level(cls, v):
        """Validate innovation level"""
        if v and v not in ['incremental', 'significant', 'breakthrough']:
            raise ValueError("Innovation level must be incremental, significant, or breakthrough")
        return v
    
    @validator('commercial_potential')
    def validate_commercial_potential(cls, v):
        """Validate commercial potential"""
        if v and v not in ['low', 'medium', 'high']:
            raise ValueError("Commercial potential must be low, medium, or high")
        return v


class PatentCreate(PatentBase):
    """Model for creating a new patent"""
    pass


class Patent(PatentBase):
    """Complete patent model with database fields"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    is_granted: bool = False
    is_active: bool = True
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "patent_number": "US10123456B2",
                "title": "Method and system for neural network optimization",
                "inventors": ["Smith, John", "Doe, Jane"],
                "assignee": "Google LLC",
                "country": "US",
                "source": "google_patents",
                "technology_keywords": ["neural networks", "optimization", "AI"],
                "impact_score": 85
            }
        }


class PatentResponse(BaseModel):
    """Model for API responses"""
    id: str
    patent_number: str
    title: str
    inventors: List[str]
    assignee: Optional[str]
    publication_date: Optional[date]
    country: str
    source: str
    primary_domain_id: Optional[str]
    technology_keywords: List[str]
    impact_score: Optional[float]
    is_granted: bool
    created_at: datetime
    
    class Config:
        from_attributes = True