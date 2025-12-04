"""
Scraping Job Data Models
"""

from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class ScrapingJobCreate(BaseModel):
    """Model for creating a scraping job"""
    job_type: str = Field(..., description="research_papers, patents, startups, trends")
    source: str = Field(..., description="arxiv, semantic_scholar, google_patents, etc.")
    config: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ScrapingJobUpdate(BaseModel):
    """Model for updating scraping job"""
    status: str = Field(..., description="running, completed, failed, partial")
    records_found: int = Field(default=0, ge=0)
    records_processed: int = Field(default=0, ge=0)
    records_inserted: int = Field(default=0, ge=0)
    records_updated: int = Field(default=0, ge=0)
    records_skipped: int = Field(default=0, ge=0)
    records_failed: int = Field(default=0, ge=0)
    error_message: Optional[str] = None
    api_calls_made: int = Field(default=0, ge=0)
    api_cost_usd: float = Field(default=0.0, ge=0)


class ScrapingJob(BaseModel):
    """Complete scraping job model"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_type: str
    source: str
    status: str = "running"
    
    # Metrics
    records_found: int = 0
    records_processed: int = 0
    records_inserted: int = 0
    records_updated: int = 0
    records_skipped: int = 0
    records_failed: int = 0
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    
    # Error tracking
    error_message: Optional[str] = None
    
    # API Usage
    api_calls_made: int = 0
    api_cost_usd: float = 0.0
    
    # Config
    config: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True