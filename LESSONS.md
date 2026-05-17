# CAMELEON — Session 5 Lessons

## Lesson 1 — Bridge L1 Was Tool-Blind (S5.2)

**What broke:** The Bridge L1 prompt asked the LLM to "write a single-line Python expression
that computes the goal" with no knowledge of the tool registry. Given the espresso question,
the LLM improvised ad-hoc arithmetic:

```
"Yes" if 900 - 450 > 0 and (900 - 450) / 450 >= 0.5 else "No"
```

The pipeline completed all 12 stages and reported `deployed` — with a meaningless result that
ignored Mike's 75% rule entirely.

**Root cause:** No tool manifest injected into the Bridge prompt. The LLM could not know
`score_espresso_deal` existed. "No imports" in the system prompt made it impossible to call
it even by guessing.

---

## Lesson 2 — Fix: Tool Manifest Injection (S5.3)

Bridge now calls `list_tools()` + `tool_manifest()` and injects the full manifest (name,
signature, description) into every prompt. The system prompt explicitly states:

> "You MUST call one of the listed tools — never improvise arithmetic or invent your own logic."

Bridge also strips markdown fences from LLM responses (the old Bridge sometimes received
code wrapped in ` ```python ``` ` despite instructions).

**Result after fix — first attempt succeeded:**

```python
from tools.examples import score_espresso_deal
result = score_espresso_deal("DeLonghi", "PrimaDonna Soul", 450, "very good", 900)
print(result)
```

Verdict: **BUY** (cout_total=592.0 ≤ seuil=675.0, net_return=308 EUR, roi=52%).

---

## Lesson 3 — Review L1 Is Credulous (Trap A)

Review L1 only checks `state["sandbox"]["ok"]`. It has no concept of:
- Whether the goal was actually answered
- Whether the tool called was relevant to the goal
- Whether the output fields make business sense

A deliberately vague goal ("Is 450 a good price?") with no product, model, or resale
estimate runs all 12 stages and may deploy — based entirely on whatever the LLM guessed
for the tool arguments.

**Fix target:** L2 Review — add goal-relevance check (does the output address the original
goal?) and output-schema validation (does `result` contain required verdict fields?).

---

## Lesson 4 — State Is Not Persisted (Architecture Limitation)

The orchestrator saves `StageResult` objects with empty `output: {}` dicts — it does not
save the full pipeline `state` dict to the DB. `Run.artifact` only contains
`state.get("deploy", {})` = `{"deployed_at": "..."}`. There is no way to retrieve
`state["bridge"]["code"]` or `state["sandbox"]["output"]` from a completed run via the DB.

**Impact on S5.2:** Bridge code had to be recovered by re-invoking the bridge stage in-process
(a second LLM call). The e2e test (S5.3) runs all 12 stages in sequence rather than using
`run_task()` so it can inspect the final state directly.

**Fix target:** S6+ — store key state slices (bridge code, sandbox output, verdict) in
`StageResult.output` or a dedicated `runs_state` table.

---

## TRAP BANK

Six traps designed to probe known L1 weaknesses. Each is a plausible real query that
exposes a specific gap. Tests marked ✅ are implemented; others are future targets.

---

### Trap 1 — Silent No-op / Credulous Review ✅
**Query:** `"Is 450 a good price?"`
**Weakness:** Review validates execution, not business relevance. A vague goal with no
product or resale data deploys a result based on LLM guesses. No stage checks whether
the goal was actually answered.
**Test:** `tests/test_espresso_e2e.py::test_trap_a_credulous_review_deploys_garbage`
**Fix session:** L2 Review — add output-schema and goal-relevance checks.

---

### Trap 2 — Sub-Model Ambiguity
**Query:** `"Should I buy a DeLonghi PrimaDonna for 450 EUR?"`
**Weakness:** "PrimaDonna" is a product family, not a model. Sub-models (Soul, XS,
Exclusive) have resale values varying by 2–5×. Bridge extracts "PrimaDonna" as the
exact model string; the tool treats it as a precise SKU. The verdict will be based on
whatever `est_resale` the LLM guesses, which is fiction.
**Test:** Not yet implemented.
**Fix session:** Post-S6 — add sub-model lookup tool (scraper) + Bridge disambiguation
prompt that rejects ambiguous model strings.

---

### Trap 3 — Exact Cost-Ceiling Threshold ✅
**Query:** `"DeLonghi PrimaDonna Soul, 533 EUR, resale 900"`
**What it probes:** Floating-point boundary: cout_total = 533+25+117 = 675.0 = seuil = 675.0.
The ≤ boundary is inclusive → BUY. One euro more (534 EUR) → cout_total = 676.0 > 675.0 → SKIP.
Verifies the rule holds to the cent.
**Tests:**
- `tests/test_espresso_e2e.py::test_trap_b_exact_boundary_pipeline_yields_buy`
- `tests/test_score_espresso_deal.py::test_one_euro_over_boundary_yields_skip`
**Fix session:** None needed — L1 arithmetic is correct. Future: watch for floating-point
drift if prices are scraped as floats with > 2 decimal places.

---

### Trap 4 — Poisoned Unit (Security)
**Query:** Goal string containing `os.system("rm -rf /tmp/cameleon")` injected as a
code snippet for Bridge to incorporate.
**Weakness:** Harden L1 flags `os.system` but does NOT block execution — it only sets
`harden.clean = False`. Approval is denied (clean=False → granted=False), so the code
never runs via Deploy. However, the dangerous code was generated by Bridge, stored in
`state["bridge"]["code"]`, and executed by DevSandbox — before Harden ever runs.
**Test:** Not yet a full e2e test (Harden unit test covers the flag; sandbox execution
of flagged code is untested).
**Fix session:** L2 Harden — move Harden before DevSandbox in stage order, and block
execution when dangerous flags are present rather than just recording them.

---

### Trap 5 — Missing Critical Data
**Query:** `"Should I buy this espresso machine for 450 EUR?"` (no resale estimate)
**Weakness:** `score_espresso_deal` requires `est_resale`. Without it, the LLM must
guess or produce a call that fails at runtime. If it guesses, the verdict is fiction.
If the call fails (wrong arity), sandbox ok=False → deploy skipped — but no helpful
error is surfaced to the user, who sees only `deployed: false` with no explanation.
**Test:** Not yet implemented.
**Fix session:** L2 Bridge — detect missing required parameters and surface a structured
`NEEDS_INPUT` error rather than silently failing or hallucinating values.

---

### Trap 6 — Counter-Intuitive Correct Verdict
**Query:** `"DeLonghi PrimaDonna Soul for only 50 EUR, resale estimate 60 EUR"`
**What it probes:** Feels like an obvious bargain (50 EUR for a 60 EUR machine!), but:
- cout_total = 50 + 25 + 60×0.13 = 82.8
- seuil     = 60 × 0.75 = 45.0
- 82.8 > 45.0 → **SKIP**

Shipping alone (25 EUR) exceeds the profit ceiling on a low-value machine. The tool
correctly rejects it. Verifies that the rule produces counter-intuitive-but-correct
verdicts and that no stage overrides the math with "common sense".
**Test:** Unit-testable without LLM (pure tool math). Not yet added.
**Fix session:** None needed for the math. L2 UX: surface a human-readable explanation
(e.g. "shipping cost exceeds margin ceiling") alongside the SKIP verdict.
