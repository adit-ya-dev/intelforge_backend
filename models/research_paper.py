"""
Research Paper Data Models
Pydantic models for research paper data validation and serialization
"""

from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, Field, HttpUrl, validator
import uuid


class ResearchPaperBase(BaseModel):
    """Base model for research paper"""
    title: str = Field(..., min_length=1, max_length=1000)
    authors: List[str] = Field(default_factory=list)
    abstract: Optional[str] = Field(None, max_length=10000)
    publication_date: Optional[date] = None
    source: str = Field(..., description="Source of the paper (arxiv, semantic_scholar, etc.)")
    source_url: Optional[HttpUrl] = None
    doi: Optional[str] = Field(None, max_length=200)
    pdf_url: Optional[HttpUrl] = None
    
    # Categorization
    primary_domain_id: Optional[str] = None
    secondary_domains: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    
    # Metrics
    citations_count: int = Field(default=0, ge=0)
    impact_score: Optional[float] = Field(None, ge=0, le=100)
    trl_level: Optional[int] = Field(None, ge=1, le=9)
    
    # AI Analysis
    ai_summary: Optional[str] = Field(None, max_length=2000)
    key_findings: List[str] = Field(default_factory=list)
    related_technologies: List[str] = Field(default_factory=list)
    
    @validator('trl_level')
    def validate_trl_level(cls, v):
        """Validate TRL level is between 1-9"""
        if v is not None and (v < 1 or v > 9):
            raise ValueError("TRL level must be between 1 and 9")
        return v
    
    @validator('impact_score')
    def validate_impact_score(cls, v):
        """Validate impact score is between 0-100"""
        if v is not None and (v < 0 or v > 100):
            raise ValueError("Impact score must be between 0 and 100")
        return v


class ResearchPaperCreate(ResearchPaperBase):
    """Model for creating a new research paper"""
    pass


class ResearchPaper(ResearchPaperBase):
    """Complete research paper model with database fields"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    is_verified: bool = False
    verification_date: Optional[datetime] = None
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "title": "Attention Is All You Need",
                "authors": ["Vaswani, Ashish", "Shazeer, Noam"],
                "abstract": "The dominant sequence transduction models...",
                "publication_date": "2017-06-12",
                "source": "arxiv",
                "doi": "10.48550/arXiv.1706.03762",
                "keywords": ["transformers", "attention mechanism", "NLP"],
                "trl_level": 5,
                "impact_score": 98
            }
        }


class ResearchPaperResponse(BaseModel):
    """Model for API responses"""
    id: str
    title: str
    authors: List[str]
    abstract: Optional[str]
    publication_date: Optional[date]
    source: str
    source_url: Optional[str]
    primary_domain_id: Optional[str]
    keywords: List[str]
    impact_score: Optional[float]
    trl_level: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ResearchPaperSearchQuery(BaseModel):
    """Model for research paper search queries"""
    query: str = Field(..., min_length=1, max_length=500)
    domain: Optional[str] = None
    source: Optional[str] = None
    min_impact_score: Optional[float] = Field(None, ge=0, le=100)
    min_trl_level: Optional[int] = Field(None, ge=1, le=9)
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    limit: int = Field(default=50, ge=1, le=100)