from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class PAStatus(str, Enum):
    REQUIRED = "required"
    NOT_REQUIRED = "not_required"
    UNKNOWN = "unknown"

class PARequirement(BaseModel):
    cpt_code: str
    description: str
    payer: str
    status: PAStatus
    criteria: Optional[List[str]] = None
    documentation_required: Optional[List[str]] = None
    url: Optional[str] = None
    last_updated: Optional[str] = None

class ResearchRequest(BaseModel):
    cpt_code: str
    payer: str
    
class ResearchResult(BaseModel):
    request: ResearchRequest
    requirement: PARequirement
    confidence_score: float
    sources: List[str]