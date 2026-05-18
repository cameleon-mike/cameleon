from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator


class MaturityLevel(int, Enum):
    STUB = 0
    NAIVE = 1
    DEFENSIVE = 2
    SMART = 3
    SELF_IMPROVING = 4
    TEMPLATED = 5


class Budget(BaseModel):
    max_steps: int = 10
    max_tokens: int = 50_000
    max_cost_eur: float = 1.0
    max_seconds: int = 300


class TaskSpec(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    goal: str
    domain: str = "generic"            # D1 — forward compat
    inputs: dict[str, Any] = {}
    tools_hint: list[str] = []
    output_schema_name: str | None = None
    budget: Budget = Field(default_factory=Budget)
    expected: str | dict | None = None  # D6 — active at L2 Review; pivot of pertinence judgement


class StageResult(BaseModel):
    stage: str
    status: Literal["pass", "fail", "skip", "retry", "needs_clarification"]  # D7: active at L2 Review
    output: dict[str, Any] = {}
    logs: list[str] = []
    cost_eur: float = 0.0
    elapsed_ms: int = 0
    ts: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))  # light win b — absolute UTC timestamp
    schema_version: int = 1             # light win c
    reasoning: str = ""                 # D8 — active at L2 Review; filled by LLM pertinence judge
    error: str | None = None


class Run(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    task: TaskSpec
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: datetime | None = None
    stages: list[StageResult] = []
    final_status: Literal["pending", "running", "deployed", "failed", "rejected", "needs_clarification"] = "pending"
    artifact: dict[str, Any] | None = None


class Action(BaseModel):
    label: str
    payload: dict[str, Any] = {}


class AxisVerdict(BaseModel):
    value: bool
    justification: str


class ReviewScorecard(BaseModel):
    is_true: AxisVerdict
    is_correct: AxisVerdict
    meets_expected: AxisVerdict
    is_possible: AxisVerdict
    needs_clarification: str | None = None


class ApprovalCard(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    run_id: UUID
    source: str
    verdict: str
    metrics: dict[str, str | float] = {}
    actions: list[Action] = []
    priority: int = 50
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = None
    resolution: str | None = None

    @field_validator("priority")
    @classmethod
    def _bounds(cls, v: int) -> int:
        if not 0 <= v <= 100:
            raise ValueError("priority must be 0-100")
        return v
