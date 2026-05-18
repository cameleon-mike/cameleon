"""L2.1.5.1 — data-layer tests for ReviewScorecard / AxisVerdict.

These models are introduced unused at this step; the Review stage still uses the legacy
ReviewVerdict. Tests cover round-trip, required-field enforcement, the needs_clarification
default, and independent settability of the 4 axes.
"""

import pytest
from pydantic import ValidationError

from cameleon.core.models import AxisVerdict, ReviewScorecard


def _all_true(justification: str = "ok") -> dict[str, AxisVerdict]:
    return {
        "is_true": AxisVerdict(value=True, justification=justification),
        "is_correct": AxisVerdict(value=True, justification=justification),
        "meets_expected": AxisVerdict(value=True, justification=justification),
        "is_possible": AxisVerdict(value=True, justification=justification),
    }


def test_scorecard_all_true_roundtrip():
    """All 4 axes True, needs_clarification=None: JSON dump/load preserves values."""
    sc = ReviewScorecard(**_all_true("sound"), needs_clarification=None)
    blob = sc.model_dump_json()
    restored = ReviewScorecard.model_validate_json(blob)
    assert restored.is_true.value is True
    assert restored.is_correct.value is True
    assert restored.meets_expected.value is True
    assert restored.is_possible.value is True
    assert restored.is_true.justification == "sound"
    assert restored.needs_clarification is None


def test_axis_verdict_justification_required():
    """value=False with empty justification is valid; constructing without justification raises."""
    av = AxisVerdict(value=False, justification="")
    assert av.value is False
    assert av.justification == ""

    with pytest.raises(ValidationError):
        AxisVerdict(value=False)  # type: ignore[call-arg]


def test_needs_clarification_default_and_explicit():
    """needs_clarification defaults to None; explicit None and a non-empty string both accepted."""
    sc_default = ReviewScorecard(**_all_true())
    assert sc_default.needs_clarification is None

    sc_explicit_none = ReviewScorecard(**_all_true(), needs_clarification=None)
    assert sc_explicit_none.needs_clarification is None

    sc_with_msg = ReviewScorecard(**_all_true(), needs_clarification="missing reference price")
    assert sc_with_msg.needs_clarification == "missing reference price"


def test_axes_independently_settable_mixed_roundtrip():
    """Each axis is independently set; mixed True/False round-trips correctly."""
    sc = ReviewScorecard(
        is_true=AxisVerdict(value=False, justification="claims 533+0=534"),
        is_correct=AxisVerdict(value=True, justification="internally consistent"),
        meets_expected=AxisVerdict(value=True, justification="structural contract met"),
        is_possible=AxisVerdict(value=False, justification="tool cannot produce that verdict"),
    )
    restored = ReviewScorecard.model_validate_json(sc.model_dump_json())
    assert restored.is_true.value is False
    assert restored.is_correct.value is True
    assert restored.meets_expected.value is True
    assert restored.is_possible.value is False
    assert restored.is_true.justification == "claims 533+0=534"
    assert restored.is_possible.justification == "tool cannot produce that verdict"
