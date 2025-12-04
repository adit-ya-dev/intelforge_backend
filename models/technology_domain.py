"""
Technology Domain Data Models
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field
import uuid


class TechnologyDomain(BaseModel):
    """Technology domain model"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., min_length=1, max_length=200)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    icon: Optional[str] = Field(None, max_length=50)
    color: Optional[str] = Field(None, max_length=20, description="Hex color code")
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "name": "Artificial Intelligence",
                "slug": "ai",
                "description": "AI, Machine Learning, Deep Learning",
                "icon": "brain",
                "color": "#3B82F6"
            }
        }