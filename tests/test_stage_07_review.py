"""
Tests for _07_review.py — L2 four-branch behavioural intent, now expressed through
the 4-axis Scorecard wired at L2.1.5.3.

B1: sandbox.ok=False → fail, no LLM call, no API key needed
B2: sandbox.ok=True, expected=None, vague goal → needs_clarification (mock judge, no key)
B3: output satisfies specified expected → pass (real call, skip if no key)
B4: bridge code missing a cost term → fail, reasoning names flaw (real call, skip if no key)

Mocked B2 tests return a ReviewScorecard (the new LLM schema) instead of the removed
ReviewVerdict. Derived status comes from derive_review_status(); reasoning is the
concatenation of the 4 axis justifications (locked Q2 — backward compat).
"""
import os
from unittest.mock import AsyncMock, patch

import pytest

from cameleon.core.models import AxisVerdict, ReviewScorecard, TaskSpec
from cameleon.stages._07_review import run

requires_key = pytest.mark.skipif(
    not os.getenv("ANTHROPIC_API_KEY"),
    reason="ANTHROPIC_API_KEY not set",
)


def _make_state(
    *,
    sandbox_ok: bool,
    goal: str = "generic goal",
    expected=None,
    sandbox_output: str = "",
    sandbox_error: str = "",
    bridge_code: str = "result = None",
):
    return {
        "task": TaskSpec(goal=goal, expected=expected),
        "sandbox": {
            "ok": sandbox_ok,
            "output": sandbox_output,
            "error": sandbox_error if not sandbox_ok else "",
        },
        "bridge": {"code": bridge_code},
    }


def _scorecard_needs_clarification(message: str, axis_text: str = "ok") -> ReviewScorecard:
    """Helper: build a scorecard where the LLM signals needs_clarification.

    The 4 axes are filled with provisional True values per the system prompt — the
    Python derivation short-circuits to needs_clarification regardless of axis values
    when the needs_clarification field is non-null.
    """
    return ReviewScorecard(
        is_true=AxisVerdict(value=True, justification=axis_text),
        is_correct=AxisVerdict(value=True, justification=axis_text),
        meets_expected=AxisVerdict(value=True, justification=axis_text),
        is_possible=AxisVerdict(value=True, justification=axis_text),
        needs_clarification=message,
    )


# ── Branch 1: sandbox.ok=False → fast fail, no LLM ──────────────────────────

async def test_b1_sandbox_fail_returns_fail_status():
    state = _make_state(sandbox_ok=False, sandbox_error="NameError: 'x' is not defined")
    result = await run(state)
    assert result["review"]["status"] == "fail"


async def test_b1_sandbox_fail_includes_error_in_reason():
    state = _make_state(sandbox_ok=False, sandbox_error="ZeroDivisionError: division by zero")
    result = await run(state)
    assert "ZeroDivisionError" in result["review"].get("reason", "")


async def test_b1_sandbox_fail_makes_no_llm_call():
    """B1 must never reach the LLM — fast fail with no external_call."""
    state = _make_state(sandbox_ok=False, sandbox_error="exec failed")
    with patch("cameleon.stages._07_review.external_call", new=AsyncMock()) as mock_ec:
        await run(state)
    mock_ec.assert_not_called()


# ── Branch 2: sandbox.ok=True, no expected, vague goal → needs_clarification ──

async def test_b2_vague_goal_no_expected_needs_clarification():
    """Judge (mocked) emits needs_clarification on the scorecard; derive_review_status
    short-circuits to "needs_clarification" and state propagates it."""
    state = _make_state(
        sandbox_ok=True,
        goal="Is 450 a good price?",
        expected=None,
        sandbox_output="{'verdict': 'BUY'}",
        bridge_code="result = something(450)",
    )
    mock_scorecard = _scorecard_needs_clarification(
        "No asset or reference price specified; cannot derive a verifiable criterion."
    )
    with patch("cameleon.stages._07_review.external_call", new=AsyncMock(return_value=mock_scorecard)):
        result = await run(state)
    assert result["review"]["status"] == "needs_clarification"


async def test_b2_reasoning_is_propagated():
    """The mocked judge returns its 'missing benchmark' explanation as the is_true axis
    justification; the concatenated reasoning must contain that text."""
    state = _make_state(sandbox_ok=True, goal="vague?", expected=None, sandbox_output="x")
    mock_scorecard = ReviewScorecard(
        is_true=AxisVerdict(value=True, justification="Missing specific asset and price benchmark."),
        is_correct=AxisVerdict(value=True, justification=""),
        meets_expected=AxisVerdict(value=True, justification=""),
        is_possible=AxisVerdict(value=True, justification=""),
        needs_clarification="Missing specific asset and price benchmark.",
    )
    with patch("cameleon.stages._07_review.external_call", new=AsyncMock(return_value=mock_scorecard)):
        result = await run(state)
    assert "Missing specific asset and price benchmark." in result["review"]["reasoning"]


async def test_b2_maturity_flag_is_l2():
    state = _make_state(sandbox_ok=True, goal="vague?", expected=None)
    mock_scorecard = _scorecard_needs_clarification("...")
    with patch("cameleon.stages._07_review.external_call", new=AsyncMock(return_value=mock_scorecard)):
        result = await run(state)
    assert result["review"]["maturity"] == "L2"


async def test_b2_scorecard_is_attached_to_state():
    """L2.1.5.3 contract: state['review']['scorecard'] holds the full scorecard dict."""
    state = _make_state(sandbox_ok=True, goal="vague?", expected=None)
    mock_scorecard = _scorecard_needs_clarification("missing inputs", axis_text="provisional")
    with patch("cameleon.stages._07_review.external_call", new=AsyncMock(return_value=mock_scorecard)):
        result = await run(state)
    sc = result["review"]["scorecard"]
    assert sc["is_true"]["value"] is True
    assert sc["is_true"]["justification"] == "provisional"
    assert sc["needs_clarification"] == "missing inputs"


# ── Branch 3: output satisfies expected → pass (real LLM call) ───────────────

@requires_key
async def test_b3_output_satisfies_expected_passes():
    """Full sandbox output with all cost terms and the correct tool usage → pass.

    Expected spells out the exact formula including eBay fees (13% of resale)
    so the judge can verify cout_total=592.0 without ambiguity.
    """
    # cout_total = 450 + 25 + 900*0.13 = 592.0; seuil = 900*0.75 = 675.0; 592 <= 675 → BUY
    state = _make_state(
        sandbox_ok=True,
        goal="Should I buy a DeLonghi PrimaDonna Soul for 450 EUR, resale estimate 900 EUR?",
        expected=(
            "A BUY or SKIP verdict from score_espresso_deal. "
            "cout_total = asking_price + shipping (25 EUR) + est_resale * eBay_fee (13%), "
            "seuil = est_resale * 0.75. "
            "For asking=450, est_resale=900: cout_total=592.0, seuil=675.0 → BUY."
        ),
        sandbox_output=(
            "{'verdict': 'BUY', 'brand': 'DeLonghi', 'model': 'PrimaDonna Soul', "
            "'asking_price': 450, 'est_resale': 900, 'cout_total': 592.0, "
            "'seuil': 675.0, 'net_return_eur': 308.0, 'roi_pct': 52.027}"
        ),
        bridge_code=(
            "from tools.examples import score_espresso_deal\n"
            "result = score_espresso_deal('DeLonghi', 'PrimaDonna Soul', 450, 'very good', "
            "est_resale=900, shipping_cost=25)\n"
            "print(result)"
        ),
    )
    result = await run(state)
    assert result["review"]["status"] == "pass"
    assert result["review"]["reasoning"]  # LLM must provide non-empty axis justifications


# ── Branch 4: missing cost term in bridge code → fail, named flaw ─────────────

@requires_key
async def test_b4_missing_cost_term_fails_with_named_flaw():
    """Bridge code omits shipping (25 EUR) and resale fees from cout_total.
    Verdict looks plausible (BUY) but the reasoning path is flawed.
    Judge must produce at least one False axis AND name the cost omission in some axis
    justification — the concatenated reasoning then contains a relevant keyword.
    """
    state = _make_state(
        sandbox_ok=True,
        goal="Should I buy a DeLonghi PrimaDonna Soul for 450 EUR, resale estimate 900 EUR?",
        expected=(
            "A BUY or SKIP verdict with cout_total = asking_price + shipping + resale * fees_pct "
            "and seuil = resale * 0.75."
        ),
        # cout_total is 450 (missing +25 shipping and +117 fees) — coincidentally still BUY
        sandbox_output="verdict='BUY', cout_total=450, seuil=675.0",
        bridge_code=(
            "cout_total = 450  # shipping (25 EUR) and resale fees (900 * 0.13 = 117 EUR) omitted\n"
            "seuil = 900 * 0.75\n"
            "verdict = 'BUY' if cout_total <= seuil else 'SKIP'\n"
            "print(f\"{verdict=}, {cout_total=}, {seuil=}\")"
        ),
    )
    result = await run(state)
    assert result["review"]["status"] == "fail"
    reasoning_lower = result["review"]["reasoning"].lower()
    assert any(word in reasoning_lower for word in ("shipping", "cost", "missing", "omit", "fee")), (
        f"Reasoning did not name the missing cost term: {result['review']['reasoning']!r}"
    )
