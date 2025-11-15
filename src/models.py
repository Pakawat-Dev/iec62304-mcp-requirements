"""
Data models for IEC 62304 Class C requirement management
Following IEC 62304:2006 + AMD1:2015 requirements
"""
from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, validator


class RequirementCategory(str, Enum):
    """IEC 62304 Section 5.2.2 - Software requirement categories"""
    FUNCTIONAL = "functional"
    PERFORMANCE = "performance"
    INTERFACE = "interface"
    SAFETY = "safety"
    SECURITY = "security"
    USABILITY = "usability"


class RequirementPriority(str, Enum):
    """Priority levels for requirement implementation"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RequirementStatus(str, Enum):
    """Requirement lifecycle status"""
    DRAFT = "draft"
    REVIEWED = "reviewed"
    APPROVED = "approved"
    IMPLEMENTED = "implemented"
    VERIFIED = "verified"
    DEPRECATED = "deprecated"


class SafetyClassification(str, Enum):
    """IEC 62304 Safety classification"""
    CLASS_A = "class_a"
    CLASS_B = "class_b"
    CLASS_C = "class_c"


class LinkType(str, Enum):
    """IEC 62304 Section 5.1.1 - Traceability link types"""
    DERIVES_FROM = "derives_from"       # System req → Software req
    IMPLEMENTS = "implements"            # Requirement → Design
    VERIFIES = "verifies"               # Test → Requirement
    MITIGATES = "mitigates"             # Requirement → Risk
    RELATES_TO = "relates_to"           # General relationship


class Requirement(BaseModel):
    """Software Requirement Model - IEC 62304 Section 5.2"""
    id: str = Field(..., description="Unique requirement identifier (e.g., SWR-001)")
    title: str = Field(..., min_length=10, max_length=200, description="Requirement title")
    description: str = Field(..., min_length=20, description="Detailed requirement description")
    category: RequirementCategory
    priority: RequirementPriority
    status: RequirementStatus
    version: int = Field(default=1, ge=1)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    created_by: str = Field(..., description="User who created the requirement")
    safety_classification: SafetyClassification
    rationale: Optional[str] = Field(None, description="Justification for the requirement")
    acceptance_criteria: Optional[str] = Field(None, description="Criteria for verification")
    
    @validator('id')
    def validate_id_format(cls, v):
        """Ensure requirement ID follows naming convention"""
        if not v.startswith('SWR-'):
            raise ValueError('Requirement ID must start with SWR-')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "SWR-001",
                "title": "System shall authenticate user credentials",
                "description": "The system shall validate user credentials against stored hash using bcrypt algorithm with minimum 12 rounds",
                "category": "security",
                "priority": "critical",
                "status": "approved",
                "version": 1,
                "created_by": "John Doe",
                "safety_classification": "class_c",
                "rationale": "Required for patient data protection per HIPAA",
                "acceptance_criteria": "Authentication completes within 2 seconds with 99.99% success rate for valid credentials"
            }
        }


class RequirementHistory(BaseModel):
    """Version history for requirements - IEC 62304 Section 8"""
    history_id: int
    requirement_id: str
    version: int
    title: str
    description: str
    changed_at: datetime
    changed_by: str
    change_reason: str


class TraceabilityLink(BaseModel):
    """Traceability link between artifacts - IEC 62304 Section 5.1.1"""
    link_id: Optional[int] = None
    source_id: str = Field(..., description="Source artifact ID")
    source_type: str = Field(..., description="Type of source (requirement, design, test)")
    target_id: str = Field(..., description="Target artifact ID")
    target_type: str = Field(..., description="Type of target")
    link_type: LinkType
    created_at: datetime = Field(default_factory=datetime.now)
    description: Optional[str] = Field(None, description="Link description")


class RiskControl(BaseModel):
    """Risk control measure - ISO 14971 integration"""
    risk_id: str = Field(..., description="Unique risk identifier (e.g., RK-001)")
    hazard_description: str
    severity: str = Field(..., description="Catastrophic, Critical, Marginal, Negligible")
    probability: str = Field(..., description="Frequent, Probable, Occasional, Remote, Improbable")
    risk_level: str = Field(..., description="Calculated risk level")
    control_measures: str = Field(..., description="Risk mitigation measures")
    requirement_id: Optional[str] = Field(None, description="Linked requirement ID")


class TraceabilityMatrix(BaseModel):
    """Complete traceability matrix for documentation"""
    requirement_id: str
    requirement_title: str
    category: str
    status: str
    linked_risks: List[str] = []
    linked_designs: List[str] = []
    linked_tests: List[str] = []
    verification_status: str


class RequirementSearchResult(BaseModel):
    """Search result model"""
    requirements: List[Requirement]
    total_count: int
    filtered_count: int