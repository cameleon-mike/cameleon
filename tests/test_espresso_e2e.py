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

# Shared expected criterion for espresso pipeline tests.
# Review L2 requires an explicit expected — without it the judge cannot verify correctness
# and emits needs_clarification, blocking deployment.  (Collateral of activating D6 / L2#1.)
#
# Describes the OUTPUT, not the implementation. Mentioning specific parameter passing
# (e.g. "shipping_cost=25 must be an explicit arg") causes false fails when Bridge uses
# the tool's default.  The judge only needs to verify the output keys are present.
_ESPRESSO_EXPECTED = (
    "score_espresso_deal returns a dict containing: verdict ('BUY' or 'SKIP'), "
    "cout_total (total acquisition cost), seuil (cost ceiling), and net_return_eur."
)


async def _run_pipeline(goal: str, expected=None) -> dict:
    await init_db()
    state: dict = {"task": TaskSpec(goal=goal, expected=expected)}
    for module_path in _STAGE_MODULES:
        mod = importlib.import_module(module_path)
        state = await mod.run(state)
    return state


async def test_espresso_pipeline_deploys_with_verdict():
    """Pipeline deploys a BUY/SKIP verdict when expected is explicitly specified.

    Review L2 (D6 active) evaluates sandbox output against the declared expected.
    With a well-formed expected, a correctly-computed verdict passes Review and deploys.

    UPDATED from Session-6 version: TaskSpec now carries expected=_ESPRESSO_EXPECTED.
    This is required collateral from activating Review L2 — anticipated in NEXT.md §L2#1.
    Without expected, Review correctly emits needs_clarification (see test below).
    """
    state = await _run_pipeline(
        "Should I buy a DeLonghi PrimaDonna Soul in very good condition for 450 EUR, resale estimate 900?",
        expected=_ESPRESSO_EXPECTED,
    )
    assert state["deploy"].get("deployed_at") is not None, (
        f"pipeline did not deploy; review={state.get('review')}"
    )
    sandbox_output = state["sandbox"].get("output", "")
    assert "BUY" in sandbox_output or "SKIP" in sandbox_output, (
        f"Expected BUY or SKIP in sandbox output, got: {sandbox_output!r}"
    )


async def test_espresso_pipeline_refuses_without_expected():
    """Review L2 refuses to deploy the same goal when no expected is specified.

    This directly tests the L2#1 gauntlet requirement: a goal that is fully specified
    but carries no declared expected is treated the same as a vague goal —
    the judge cannot prove correctness and emits needs_clarification.
    """
    state = await _run_pipeline(
        "Should I buy a DeLonghi PrimaDonna Soul in very good condition for 450 EUR, resale estimate 900?",
        expected=None,
    )
    assert state["deploy"].get("deployed_at") is None, (
        "Pipeline should not deploy when no expected is set"
    )
    assert state["review"]["status"] in ("needs_clarification", "fail")


async def test_trap_a_vague_goal_refused_by_review_l2():
    """TRAP A — Credulous Review (L2 FIX CONFIRMED).

    A deliberately vague goal with no product, no model, and no resale estimate.
    Review L2 correctly refuses deployment by returning needs_clarification or fail.

    L1 behaviour: would deploy if sandbox.ok=True (no relevance check existed).
    L2 behaviour: Review emits needs_clarification (or fail if sandbox also failed)
                  → Approval denies → deployed_at is None.

    The old assertion "if deployed → approval.granted" is replaced by the L2 assertion
    "never deploys" — the lock has flipped as documented in NEXT.md §Trap Bank row 1.
    """
    state = await _run_pipeline("Is 450 a good price?", expected=None)

    assert "review" in state
    assert state["review"]["status"] in ("fail", "needs_clarification"), (
        f"Review L2 should refuse vague goal, got: {state['review']['status']}"
    )
    assert state["deploy"].get("deployed_at") is None, (
        "Vague goal without expected must never deploy under Review L2"
    )
    assert state["approval"]["granted"] is False


async def test_trap_b_exact_boundary_pipeline_yields_buy():
    """TRAP B — Exact cost-ceiling boundary.

    asking_price=533, est_resale=900:
      cout_total = 533 + 25 + 900*0.13 = 675.0
      seuil     = 900 * 0.75           = 675.0
      675.0 <= 675.0  →  BUY  (boundary is inclusive)

    One euro more (534 EUR) flips to SKIP — verified by
    test_one_euro_over_boundary_yields_skip in test_score_espresso_deal.py.

    UPDATED from Session-6 version: TaskSpec now carries expected=_ESPRESSO_EXPECTED.
    """
    state = await _run_pipeline(
        "DeLonghi PrimaDonna Soul, asking 533 EUR, resale estimate 900 EUR, very good condition. Buy or skip?",
        expected=_ESPRESSO_EXPECTED,
    )
    assert state["deploy"].get("deployed_at") is not None, (
        f"pipeline did not deploy; review={state.get('review')}"
    )
    sandbox_output = state["sandbox"].get("output", "")
    assert "BUY" in sandbox_output, (
        f"Expected BUY at exact boundary (cout_total=seuil=675), got: {sandbox_output!r}"
    )
