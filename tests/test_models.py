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


def test_task_spec_expected_default_is_none():
    t = TaskSpec(goal="foo")
    assert t.expected is None  # D6 — active at L2 Review


def test_task_spec_expected_accepts_string_and_dict():
    t1 = TaskSpec(goal="foo", expected="verdict must be BUY or SKIP")
    assert isinstance(t1.expected, str)
    t2 = TaskSpec(goal="foo", expected={"verdict": "BUY"})
    assert isinstance(t2.expected, dict)


def test_stage_result_reasoning_default_is_empty():
    s = StageResult(stage="intake", status="pass")
    assert s.reasoning == ""  # D8 — active at L2 Review


def test_stage_result_reasoning_roundtrips():
    s = StageResult(stage="review", status="needs_clarification", reasoning="Goal is too vague to evaluate.")
    restored = StageResult.model_validate_json(s.model_dump_json())
    assert restored.reasoning == "Goal is too vague to evaluate."


def test_run_final_status_needs_clarification_is_valid():
    run = Run(task=TaskSpec(goal="foo"), final_status="needs_clarification")
    assert run.final_status == "needs_clarification"  # D7/Correction-1: distinct from rejected


def test_run_needs_clarification_roundtrips_json():
    run = Run(task=TaskSpec(goal="foo"), final_status="needs_clarification")
    restored = Run.model_validate_json(run.model_dump_json())
    assert restored.final_status == "needs_clarification"


def test_stage_result_schema_version_default_is_one():
    s = StageResult(stage="intake", status="pass")
    assert s.schema_version == 1  # light win c


def test_stage_result_ts_is_timezone_aware():
    from datetime import timezone as tz
    s = StageResult(stage="intake", status="pass")
    assert s.ts.tzinfo is not None  # light win b — absolute UTC timestamp, not naive


def test_stage_result_needs_clarification_is_valid_status():
    s = StageResult(stage="bridge", status="needs_clarification")  # D7 — active at L2 Review
    assert s.status == "needs_clarification"
