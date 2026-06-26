from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional
from pydantic import BaseModel, Field


class DeltaOperation(str, Enum):
    ADD = "ADD"
    MODIFY_CONFIDENCE = "MODIFY_CONFIDENCE"
    UPDATE_CONTENT = "UPDATE_CONTENT"
    DEPRECATE = "DEPRECATE"


class DeltaStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class IdentityCore(BaseModel):
    """L0 Immutable Identity Anchor - encrypted and signed, never changes"""
    name: str
    core_values: List[str] = Field(max_length=5)
    absolute_boundaries: List[str] = Field(max_length=3)
    created_at: datetime = Field(default_factory=datetime.now)
    version: str = "1.0"


class BeliefNode(BaseModel):
    """Single belief node in the DAG network"""
    id: str
    content: str
    confidence: float = Field(ge=0.0, le=1.0, default=0.75)
    dependencies: List[str] = Field(default_factory=list)
    layer: str = "viewpoint"  # axiom / principle / viewpoint
    source: str = "human"  # human / evolution
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class BeliefNetwork(BaseModel):
    """Complete belief DAG network"""
    version: str = "1.0"
    beliefs: Dict[str, BeliefNode] = Field(default_factory=dict)
    tensions: List[Dict] = Field(default_factory=list)

    def get_active(self) -> List[BeliefNode]:
        return [b for b in self.beliefs.values() if b.is_active]


class DeltaPatch(BaseModel):
    """Evolutionary delta patch proposal"""
    id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    operation: DeltaOperation
    target_belief_id: Optional[str] = None
    payload: Dict = Field(default_factory=dict)
    reason: str = ""
    source_evidence: List[str] = Field(default_factory=list)
    status: DeltaStatus = DeltaStatus.PENDING
    conflict_warning: Optional[str] = None


class MemoryItem(BaseModel):
    """Single memory entry with decay"""
    id: str
    content: str
    level: str = "longterm"  # core / longterm / session
    self_relevance_score: float = Field(ge=0.0, le=1.0, default=0.5)
    timestamp: datetime = Field(default_factory=datetime.now)
    decay_factor: float = 1.0


class ModeProfile(BaseModel):
    """Relational mode profile - weight shifts only, no personality split"""
    name: str
    description: str = ""
    confidence_multipliers: Dict[str, float] = Field(default_factory=dict)
    boundary_looseness: float = Field(ge=0.0, le=0.2, default=0.0)
    inhibit_rules: List[str] = Field(default_factory=list)
    tone_shift: str = "neutral"


class Fingerprint(BaseModel):
    """Sublingual style fingerprint - 9 dimensional features"""
    avg_sentence_length: float = 0.0
    neg_word_ratio: float = 0.0
    metaphor_density: float = 0.0
    first_person_ratio: float = 0.0
    abstract_vs_concrete: float = 0.0
    connective_ratio: float = 0.0
    parenthesis_usage: float = 0.0
    punctuation_profile: Dict[str, float] = Field(default_factory=dict)
    filler_ratio: float = 0.0


class TestResult(BaseModel):
    """Validation test result"""
    score: float = Field(ge=0.0, le=1.0)
    detail: str = ""


class PersonaManifest(BaseModel):
    """Project manifest and version tracking"""
    version: str = "1.1.0"
    data_schema_version: str = "1.0"
    created_at: datetime = Field(default_factory=datetime.now)
    evolution_count: int = 0
    active_mode: str = "default"
    last_merged_delta: Optional[str] = None
    fingerprint_built: bool = False
