from uuid import uuid4
import pytest
from pydantic import ValidationError

from cameleon.core.models import TaskSpec, Budget, Run, StageResult, ApprovalCard


def test_task_spec_budget_defaults():
    t = TaskSpec(goal="foo")
    assert t.budget.max_steps == 10
    assert t.budget.max_tokens == 50_000
    assert t.budget.max_cost_eur == 1.0
    assert t.budget.max_seconds == 300


def test_task_spec_domain_default():
    t = TaskSpec(goal="foo")
    assert t.domain == "generic"


def test_run_roundtrip_json():
    run = Run(
        task=TaskSpec(goal="roundtrip"),
        stages=[
            StageResult(stage="intake", status="pass"),
            StageResult(stage="roadmap", status="skip"),
        ],
        final_status="deployed",
    )
    json_str = run.model_dump_json()
    restored = Run.model_validate_json(json_str)
    assert restored.id == run.id
    assert restored.task.id == run.task.id
    assert restored.final_status == "deployed"
    assert len(restored.stages) == 2


def test_approval_card_priority_out_of_range():
    with pytest.raises(ValidationError):
        ApprovalCard(run_id=uuid4(), source="x", verdict="y", priority=150)


def test_two_task_specs_have_different_ids():
    t1 = TaskSpec(goal="x")
    t2 = TaskSpec(goal="x")
    assert t1.id != t2.id


def test_task_spec_empty_goal_is_valid():
    t = TaskSpec(goal="")
    assert t.goal == ""
