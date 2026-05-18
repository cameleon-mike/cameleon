"""L2.1.5.2 — truth-table tests for derive_review_status().

Pure-logic step: the function is defined in _07_review.py but is not yet wired into
the Review stage's run(). These tests cover all derivation rules:

  1. needs_clarification is not None  -> "needs_clarification"  (wins over everything)
  2. all 4 axes .value is True        -> "pass"
  3. any axis .value is False         -> "fail"
"""

from cameleon.core.models import AxisVerdict, ReviewScorecard
from cameleon.stages._07_review import derive_review_status


def _axis(value: bool, justification: str = "j") -> AxisVerdict:
    return AxisVerdict(value=value, justification=justification)


def _make(
    is_true: bool = True,
    is_correct: bool = True,
    meets_expected: bool = True,
    is_possible: bool = True,
    needs_clarification: str | None = None,
) -> ReviewScorecard:
    return ReviewScorecard(
        is_true=_axis(is_true),
        is_correct=_axis(is_correct),
        meets_expected=_axis(meets_expected),
        is_possible=_axis(is_possible),
        needs_clarification=needs_clarification,
    )


def test_all_true_no_clarification_is_pass():
    sc = _make()
    assert derive_review_status(sc) == "pass"


def test_is_true_false_others_true_is_fail():
    sc = _make(is_true=False)
    assert derive_review_status(sc) == "fail"


def test_is_correct_false_others_true_is_fail():
    sc = _make(is_correct=False)
    assert derive_review_status(sc) == "fail"


def test_meets_expected_false_others_true_is_fail_s2_mirror_cause():
    # S2-mirror cause: Review NAMES a contradiction (is_true / is_correct would be False)
    # but a purely structural `expected` keeps meets_expected=True. Here we isolate the
    # axis: meets_expected=False alone must produce "fail". The S2 scenario itself
    # surfaces in L2.1.5.5 via the closure-criterion tests.
    sc = _make(meets_expected=False)
    assert derive_review_status(sc) == "fail"


def test_is_possible_false_others_true_is_fail():
    sc = _make(is_possible=False)
    assert derive_review_status(sc) == "fail"


def test_multiple_axes_false_is_fail():
    sc = _make(is_true=False, is_correct=False)
    assert derive_review_status(sc) == "fail"
    sc2 = _make(is_true=False, is_correct=False, meets_expected=False, is_possible=False)
    assert derive_review_status(sc2) == "fail"


def test_needs_clarification_wins_over_all_true():
    # Precedence: clarification beats pass. Even when all 4 axes are True, a non-null
    # needs_clarification field forces the derived status to "needs_clarification".
    sc = _make(needs_clarification="missing reference price")
    assert sc.is_true.value is True
    assert sc.is_correct.value is True
    assert sc.meets_expected.value is True
    assert sc.is_possible.value is True
    assert derive_review_status(sc) == "needs_clarification"
