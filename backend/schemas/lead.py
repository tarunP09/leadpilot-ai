from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

LeadStatus = Literal["New", "Contacted", "Hot", "Won", "Lost"]

class LeadCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    company: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: LeadStatus = "New"

class LeadUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    company: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[LeadStatus] = None

class LeadResponse(LeadCreate):
    id: str
    owner_id: str
    created_at: datetime