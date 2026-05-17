import importlib
import os

import pytest

from cameleon.core.db import init_db
from cameleon.core.models import TaskSpec

pytestmark = pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set",
)

_STAGE_MODULES = [
    "cameleon.stages._01_intake",
    "cameleon.stages._02_roadmap",
    "cameleon.stages._03_dryrun",
    "cameleon.stages._04_toolkit",
    "cameleon.stages._05_bridge",
    "cameleon.stages._06_devsandbox",
    "cameleon.stages._07_review",
    "cameleon.stages._08_staging",
    "cameleon.stages._09_harden",
    "cameleon.stages._10_approval",
    "cameleon.stages._11_deploy",
    "cameleon.stages._12_watchdog",
]


async def _run_pipeline(goal: str) -> dict:
    await init_db()
    state: dict = {"task": TaskSpec(goal=goal)}
    for module_path in _STAGE_MODULES:
        mod = importlib.import_module(module_path)
        state = await mod.run(state)
    return state


async def test_espresso_pipeline_deploys_with_verdict():
    state = await _run_pipeline(
        "Should I buy a DeLonghi PrimaDonna Soul in very good condition for 450 EUR, resale estimate 900?"
    )
    assert state["deploy"].get("deployed_at") is not None, "pipeline did not deploy"
    sandbox_output = state["sandbox"].get("output", "")
    assert "BUY" in sandbox_output or "SKIP" in sandbox_output, (
        f"Expected BUY or SKIP in sandbox output, got: {sandbox_output!r}"
    )


async def test_trap_a_credulous_review_deploys_garbage():
    """TRAP A — Silent no-op / credulous Review (L1 KNOWN LIMITATION).

    A deliberately vague goal with no product, no model, and no resale estimate
    runs all 12 stages without crashing. Review L1 only checks sandbox.ok — it
    has no concept of business relevance, goal coverage, or output correctness.
    If Bridge generates syntactically-valid code (even with made-up arguments),
    the pipeline approves and deploys a result with no verified business meaning.

    FIX TARGET: L2 Review — add goal-relevance and output-schema validation.
    """
    state = await _run_pipeline("Is 450 a good price?")

    # All 12 stage keys are present — pipeline always runs to a terminal state.
    assert "review" in state
    assert "deploy" in state

    # L1 Review has no business-relevance concept — only execution pass/fail.
    # This assertion LOCKS the documented L1 behaviour; it must flip in L2 Review.
    assert "relevance" not in state["review"]

    if state["deploy"].get("deployed_at") is not None:
        # Credulous path: pipeline deployed without verifying business correctness.
        # Whatever the LLM guessed was accepted as long as sandbox.ok was True.
        assert state["approval"]["granted"] is True
    else:
        # Sandbox failed to run (LLM couldn't form valid args) — still no relevance check.
        assert state["review"]["status"] == "fail"


async def test_trap_b_exact_boundary_pipeline_yields_buy():
    """TRAP B — Exact cost-ceiling boundary.

    asking_price=533, est_resale=900:
      cout_total = 533 + 25 + 900*0.13 = 675.0
      seuil     = 900 * 0.75           = 675.0
      675.0 <= 675.0  →  BUY  (boundary is inclusive)

    One euro more (534 EUR) flips to SKIP — verified by
    test_one_euro_over_boundary_yields_skip in test_score_espresso_deal.py.
    """
    state = await _run_pipeline(
        "DeLonghi PrimaDonna Soul, asking 533 EUR, resale estimate 900 EUR, very good condition. Buy or skip?"
    )
    assert state["deploy"].get("deployed_at") is not None, "pipeline did not deploy"
    sandbox_output = state["sandbox"].get("output", "")
    assert "BUY" in sandbox_output, (
        f"Expected BUY at exact boundary (cout_total=seuil=675), got: {sandbox_output!r}"
    )
