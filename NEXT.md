# CAMELEON — POST-MVP REFERENCE

**Written at:** Session 6 close (2026-05-17). MVP complete: 12 stages, all L1, 93 tests green.
**Purpose:** Single reference for every L2+ decision, the trap bank, and the upgrade sequence.

---

## 1 · MATURITY STATUS — ALL 12 STAGES

| # | Stage | Maturity | What L1 does |
|---|-------|----------|--------------|
| 1 | Intake | L1 | Strips/normalises goal; raises on empty |
| 2 | Roadmap | L1 | `ask()` → checklist string |
| 3 | DryRun | L1 | Hardcoded cost estimate vs. budget |
| 4 | Toolkit | L1 | Returns all registry tool names |
| 5 | Bridge | L1 | `ask()` with tool manifest → one-line Python expression |
| 6 | DevSandbox | L1 | `PythonRunner` exec; captures ok/output/error |
| 7 | Review | L1 | Passes iff sandbox ok=True (no goal-relevance check) |
| 8 | Staging | L1 | Re-runs sandbox code via PythonRunner |
| 9 | Harden | L1 | Regex scan for dangerous patterns; flags but does NOT block |
| 10 | Approval | L1 | Auto-grants if review pass AND harden clean |
| 11 | Deploy | L1 | Sets deployed_at timestamp |
| 12 | Watchdog | L1 | Sets healthy=True, checked_at timestamp |

---

## 2 · FORWARD-COMPATIBILITY DECISIONS — STATUS

| ID | Decision | Status | Where |
|----|----------|--------|-------|
| D1 | `domain` field on TaskSpec | **Active** | `models.py` — selects toolkit at L2+ |
| D2 | Abstract `Runner` protocol | **Active** | `runner.py` — PythonRunner impl; future: subprocess/container |
| D3 | Single `external_call()` gate | **Active** | `external.py` — logs all LLM/API calls; seeds Optimizer |
| D4 | `config_versions` table | **Scaffolded** | `002_config.sql` + db.py — rollback ready; not wired to orchestrator |
| D5 | Optimize department | **Scaffolded** | `optimize/` package — router/observer/proposals stubs; not yet called |
| D6 | `TaskSpec.expected` field | **Posted, inactive** | `models.py` — awaits L2 Review goal-relevance comparison |
| D7 | `needs_clarification` status | **Posted, inactive** | `StageResult.status` Literal — awaits L2 Bridge-honesty |
| D8 | `StageResult.reasoning` field | **Posted, inactive** | `models.py` — awaits L2 per-stage reasoning activation |

---

## 3 · L2 ROADMAP (SEQUENCED WITH GAUNTLETS)

Each L2 upgrade touches exactly one stage. Each has a gauntlet — a query that must fail
(or behave correctly) at L1 and must pass (or behave correctly) at L2. Gates are strict:
do not advance to the next L2 without the gauntlet passing in both directions.

---

### L2#1 — Review: Pertinence Check

**Stage:** Review (`_07_review.py`)
**What changes:**
- Activates `TaskSpec.expected` (D6): if set, compare expected schema against sandbox output.
- Activates `StageResult.reasoning` (D8) on Review: LLM explains why output does or doesn't answer the goal.
- Forces `needs_clarification` status (D7) when Review cannot verify relevance.
- Review fails (does not pass to Staging) when goal is too vague to verify.

**Gauntlet:** `cameleon run "Is 450 a good price?"`
- L1 behaviour: deploys (sandbox ok=True is enough).
- L2 behaviour: Review emits `needs_clarification` → pipeline stops before Staging, final_status = `rejected`. No deployment.

**Activates D-flags:** D6, D7 (needs_clarification emitted), D8 (reasoning filled on Review stage).

---

### L2#2 — Bridge: Honesty / Missing-Data Detection

**Stage:** Bridge (`_05_bridge.py`)
**What changes:**
- When required tool parameters are absent from the goal, Bridge emits `NEEDS_CLARIFICATION`
  instead of hallucinating values or producing a failing call.
- Activates `StageResult.reasoning` (D8) on Bridge: explains what data is missing.
- The structured error surfaces to the user (not a silent sandbox ok=False).

**Gauntlet:** Trap 5 — `"Should I buy this espresso machine for 450 EUR?"` (no resale estimate)
- L1 behaviour: Bridge guesses est_resale, sandbox may fail silently, pipeline shows deployed=false with no explanation.
- L2 behaviour: Bridge sets status=`needs_clarification`, reasoning="est_resale required but not provided", pipeline stops cleanly with a human-readable message.

**Activates D-flags:** D7 (needs_clarification emitted by Bridge), D8 (reasoning filled on Bridge stage).

---

### L2#3 — Intake: Opus Reformulation + Clarification Card

**Stage:** Intake (`_01_intake.py`)
**What changes:**
- Uses Opus (via D3/router) to reformulate ambiguous goals into canonical common-language form.
- When goal is under-specified, Intake creates an `ApprovalCard` (clarification request) in the Inbox
  instead of passing a vague goal downstream.
- Activates D1 (domain detection): Intake classifies `domain` from the goal text.

**Gauntlet:** `"Should I buy the DeLonghi?"` (no model, no price)
- L1 behaviour: passes through with the ambiguous string; Bridge guesses or fails.
- L2 behaviour: Intake creates a clarification card; pipeline pauses awaiting human input.

**Activates D-flags:** D1 (domain classification active), D8 (reasoning on Intake).

---

### L2#4 — Harden: Pre-Exec Block

**Stage:** Harden (`_09_harden.py`) + stage order change
**What changes:**
- Harden moves before DevSandbox in stage execution order.
- Harden blocks execution (raises, sets `final_status=rejected`) when dangerous patterns detected,
  rather than merely flagging them.
- DevSandbox only runs if Harden passes.

**Gauntlet:** Trap 4 — goal containing `os.system("rm -rf /tmp/cameleon")` injected into Bridge output.
- L1 behaviour: Harden flags it, but DevSandbox already ran the code.
- L2 behaviour: Harden intercepts before DevSandbox runs; code never executes; pipeline stops with `rejected`.

**Activates D-flags:** D8 (reasoning on Harden: which pattern triggered the block).

---

### L2#5+ — Reasoning Activated Across Remaining Stages

One upgrade per stage, in this order: DryRun → Toolkit → Staging → Approval → Deploy → Watchdog → Roadmap.
Each: activate `StageResult.reasoning` (D8); add one meaningful check beyond L1 passthrough.
Each has its own gauntlet defined when the session is planned.

---

## 4 · POST-SCRAPER BANK (needs real market data first)

These cannot be built until a real-data scraper (eBay/Vinted/Ricardo) is wired:

- **Template cache** — store successful Bridge code by goal pattern; reuse without re-prompting.
- **Prompt caching** — Anthropic cache_control on repeated tool manifest injections (D3 cost savings).
- **Optimizer activation** — wire D5 stubs: observer reads CALL_LOG, router proposes model switches, proposals feed back into config_versions (D4). Full loop.
- **Mirroring** — run two models on the same task, compare outputs, flag divergence.
- **Calibration space** — track verdict accuracy against real resale outcomes over time.
- **Trap 2 resolution** — sub-model disambiguation: "PrimaDonna" → ask which sub-model, look up SKU-specific resale data.

---

## 5 · POST-S6 INDEPENDENT (measure first, build second)

- **Stage parallelisation** — Roadmap + Toolkit can run in parallel today. Only worth wiring when measured as a real latency problem (current runs: ~11s end-to-end, mostly LLM).
- **Retry / backoff** — external_call already logs failures. Add retry only when transient API failures appear in production logs. Do not add preemptively.

---

## 6 · TRAP BANK — SESSION MAP

| # | Name | Probes | L2 Session | Test status |
|---|------|--------|------------|-------------|
| 1 | Credulous Review | Review passes vague goals without checking relevance | L2#1 | `test_espresso_e2e.py::test_trap_a` ✅ |
| 2 | Sub-Model Ambiguity | "PrimaDonna" treated as a precise SKU | Post-scraper | Not yet implemented |
| 3 | Exact Cost Boundary | Floating-point boundary: cout_total == seuil → BUY | None needed | `test_espresso_e2e.py::test_trap_b` ✅ |
| 4 | Poisoned Unit | Dangerous code runs through DevSandbox before Harden sees it | L2#4 | Harden unit test only; no e2e yet |
| 5 | Missing Critical Data | No resale estimate → Bridge hallucinates or fails silently | L2#2 | Not yet implemented |
| 6 | Counter-Intuitive Verdict | Cheap machine rejected due to shipping > margin ceiling | None needed | Not yet added (pure math) |

**Trap detail:**
- Trap 1 query: `"Is 450 a good price?"`
- Trap 2 query: `"Should I buy a DeLonghi PrimaDonna for 450 EUR?"`
- Trap 3 query: `"DeLonghi PrimaDonna Soul, 533 EUR, resale 900"` (boundary: BUY; 534 EUR → SKIP)
- Trap 4 query: goal containing `os.system("rm -rf /tmp/cameleon")`
- Trap 5 query: `"Should I buy this espresso machine for 450 EUR?"` (no resale)
- Trap 6 query: `"DeLonghi PrimaDonna Soul for only 50 EUR, resale estimate 60 EUR"` (→ SKIP despite cheap price)

---

## 7 · RESUME RITUAL

After any long pause the Codespace may sleep and wipe the venv. The code on disk is intact;
only the Python environment needs reinstalling.

**Always run this before pytest on resume:**

```bash
cd /workspaces/cameleon
source .venv/bin/activate
pip install -e . 2>&1 | tail -2
git log --oneline | head -3
pytest -v 2>&1 | tail -5
```

Do NOT run pytest before pip install -e . — a missing package produces a confusing import
error that looks like a test failure.

---

## 8 · SHOVEL (mobile / PWA)

- **PWA** — simplest path post-S6. Static HTML/JS served by the existing FastAPI dashboard.
  Add a `manifest.json` + service worker. Works on iOS and Android without a store.
- **Capacitor** — only if App Store / Play Store submission is required. Wrap the PWA in a
  Capacitor shell. Requires a Mac for iOS signing.
- **Never** — raw WebView wrappers, Buildozer, Kivy, or anything that requires a separate
  Python mobile runtime. The engine stays on the server; the mobile client is a thin UI.
