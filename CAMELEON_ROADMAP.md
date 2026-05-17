# CAMELEON — MASTER BUILD ROADMAP

**Audience**: Claude Code (executor), Mike (director), Claude-in-chat (validator).
**This file is the single source of truth.** Read it fully before any action. Never skip a test gate. Never start the next step before the current one passes.

---

## 0 · ROLES & PROTOCOL

- **Mike** directs. He is not a coder. He runs commands when told, pastes outputs back.
- **Claude Code** (you) writes all code, runs all tests, reports.
- **Claude-in-chat** validates each report Mike relays, then authorizes the next step.

**The iron rules:**

1. Work **one step at a time**. Never batch steps. Never jump ahead.
2. After **every step**, run that step's test gate yourself.
3. If a test **passes** → produce a STEP REPORT (format in §1) and STOP. Wait for Mike to relay validation.
4. If a test **fails** → produce a STEP ERROR (format in §1) and STOP. Do not attempt the next step. Do not "try to be helpful" by continuing.
5. After the **last step of a session** → produce a SESSION REPORT (format in §1) and STOP.
6. Never commit code unless that step's tests are green.
7. Never add dependencies not listed in this file.
8. Never use Docker, Postgres, Kivy, or Buildozer. SQLite + native only.
9. Never refactor outside the step's scope. One step touches only what it declares.
10. If something in this file is ambiguous, STOP and ask via a STEP ERROR rather than guessing.

---

## 1 · MANDATORY REPORT FORMATS

After each step, output EXACTLY one of these blocks, nothing else after it:

```
═══════════════════════════════════
STEP REPORT — S<session>.<step>
═══════════════════════════════════
STATUS: ✅ PASS
BUILT:
  - <file> : <one-line purpose>
TESTS RUN:
  - <command>
  - RESULT: <X passed, Y failed, Z skipped>
  - <paste full pytest -v tail, max 20 lines>
DEVIATIONS: <anything done differently from this file, or "none">
EXTRA INSTALLS: <any apt/pip beyond the declared list, or "none">
NEXT: S<session>.<step+1> ready — awaiting Mike's go
═══════════════════════════════════
```

```
═══════════════════════════════════
STEP ERROR — S<session>.<step>
═══════════════════════════════════
STATUS: ❌ FAIL
WHAT I TRIED: <short>
ERROR (verbatim): <paste exact error>
MY DIAGNOSIS: <short>
WHAT I NEED: <a decision from Mike/Claude, or permission to try X>
═══════════════════════════════════
```

```
═══════════════════════════════════
SESSION <n> REPORT
═══════════════════════════════════
STATUS: <PASS / PARTIAL / BLOCKED>
ALL TESTS: <total passed/failed/skipped>
FILE TREE: <output of: find . -type f -not -path './.venv/*' -not -path './.git/*'>
COMMITS: <output of: git log --oneline>
GOTCHAS FOR THE REVIEWER: <bullets>
READY FOR SESSION <n+1>: <yes / no — blocked on X>
═══════════════════════════════════
```

---

## 2 · ENVIRONMENT (HARD FACTS)

- Host: GitHub Codespace, Ubuntu, x86_64. Real Linux. Pip wheels work normally.
- Working dir: `/workspaces/cameleon`
- Python: 3.11+ (`python3`). Use `venv` + `pip`. No uv, no poetry.
- DB: **SQLite** via `aiosqlite`. Single file. No server.
- LLM: Anthropic SDK. Model string: `claude-sonnet-4-5`. If a 404 occurs, STEP ERROR asking Mike to check current model name.
- API key: read from `.env` via `python-dotenv`. Mike adds it; if missing, LLM tests skip (acceptable).
- Allowed dependencies, total, for the whole project:
  `anthropic`, `pydantic>=2`, `aiosqlite`, `pytest`, `pytest-asyncio`, `python-dotenv`, `rich`, `typer`, `fastapi`, `uvicorn[standard]`
- Anything else → STEP ERROR, do not install silently.

---

## 3 · THE FIVE FORWARD-COMPATIBILITY DECISIONS

Three are built in Session 1 (zero added complexity, prevents future rewrites):

- **D1 — `domain` field**: `TaskSpec` carries `domain: str = "generic"`. Unused now; later selects which toolkit loads.
- **D2 — abstract `Runner`**: code execution goes through a `Runner` protocol with one impl now (`PythonRunner`). Later: video/CAD/sim runners implement the same interface.
- **D3 — single external gate**: every call leaving the process (LLM, future APIs) goes through ONE function `external_call()` that logs input/output/cost/latency. Makes the future Optimizer possible.

Two are deferred to Session 2+ (useless until the engine runs):

- **D4 — `config_versions` table**: snapshots for routing rollback. Session 2.
- **D5 — abstract Optimize department**: observe→propose→approve→rollback framework. Session 2+.

---

## 4 · THE 12 STAGES (reference — built across Sessions 2-4)

1 Intake · 2 Roadmap · 3 DryRun · 4 Toolkit · 5 Bridge · 6 DevSandbox · 7 Review · 8 Staging · 9 Harden · 10 Approval · 11 Deploy · 12 Watchdog

Each stage = one file `cameleon/stages/_NN_name.py` exporting `async def run(state: dict) -> dict`. Each stage starts at maturity **L1 (Naive)**. Upgrades to L2+ are future sessions, not now.

---

# SESSION 1 — FOUNDATION

Goal: skeleton + contracts + DB + LLM + registry + the 3 forward decisions. ~18 tests green. No stages, no orchestrator, no CLI.

### S1.1 — Skeleton + git

Create at `/workspaces/cameleon`:

```
.env.example
.gitignore
README.md
pyproject.toml
cameleon/__init__.py
cameleon/core/__init__.py
cameleon/core/models.py
cameleon/core/db.py
cameleon/core/llm.py
cameleon/core/registry.py
cameleon/core/external.py          # D3 — the single external gate
cameleon/core/runner.py            # D2 — abstract Runner
cameleon/migrations/001_init.sql
tools/__init__.py
tools/examples.py
tests/__init__.py
tests/conftest.py
tests/test_models.py
tests/test_db.py
tests/test_llm.py
tests/test_registry.py
tests/test_external.py
tests/test_runner.py
```

All `.py` are valid stubs (`# Cameleon — filled in S1.X`). SQL empty.

`pyproject.toml`: name `cameleon`, version `0.1.0`, requires-python `>=3.11`, the exact dependency list from §2, and:
```
[tool.pytest.ini_options]
asyncio_mode = "auto"
```

`.env.example`:
```
ANTHROPIC_API_KEY=
DATABASE_PATH=/workspaces/cameleon/cameleon.db
LOG_LEVEL=INFO
```

`.gitignore`: `__pycache__/`, `*.pyc`, `.venv/`, `.env`, `.pytest_cache/`, `*.db`, `dist/`, `*.egg-info/`

`README.md`: one section "How to run" with venv + `pip install -e .` + `pytest`.

`git init`, set user.email `mike@cameleon.local`, user.name `Mike`, commit `S1.1 skeleton`.

**TEST GATE S1.1:**
```bash
cd /workspaces/cameleon
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
python -c "import cameleon.core.models, cameleon.core.db, cameleon.core.llm, cameleon.core.registry, cameleon.core.external, cameleon.core.runner; print('IMPORTS_OK')"
pytest -v
```
PASS = prints `IMPORTS_OK`, pytest runs 0 tests, no errors. → STEP REPORT.

### S1.2 — Contracts (models.py)

Fill `cameleon/core/models.py`:

```python
from datetime import datetime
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

class StageResult(BaseModel):
    stage: str
    status: Literal["pass", "fail", "skip", "retry"]
    output: dict[str, Any] = {}
    logs: list[str] = []
    cost_eur: float = 0.0
    elapsed_ms: int = 0
    error: str | None = None

class Run(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    task: TaskSpec
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: datetime | None = None
    stages: list[StageResult] = []
    final_status: Literal["pending","running","deployed","failed","rejected"] = "pending"
    artifact: dict[str, Any] | None = None

class Action(BaseModel):
    label: str
    payload: dict[str, Any] = {}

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
```

Fill `tests/test_models.py` — exactly 6 tests:
1. `TaskSpec(goal="foo")` → budget defaults 10/50000/1.0/300.
2. `TaskSpec(goal="foo").domain == "generic"` (D1 default present).
3. Run with 2 StageResults → `model_dump_json()` → `model_validate_json()` → ids + final_status match.
4. `ApprovalCard(run_id=uuid4(), source="x", verdict="y", priority=150)` raises `ValidationError`.
5. Two `TaskSpec(goal="x")` have different `.id`.
6. `TaskSpec(goal="")` valid at model level (`.goal == ""`).

**TEST GATE S1.2:** `pytest tests/test_models.py -v` → 6 passed. → STEP REPORT.

### S1.3 — Database (db.py + migration + conftest)

`cameleon/migrations/001_init.sql`:
```sql
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    task TEXT NOT NULL,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at TEXT,
    stages TEXT NOT NULL DEFAULT '[]',
    final_status TEXT NOT NULL DEFAULT 'pending',
    artifact TEXT
);
CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(final_status);
CREATE INDEX IF NOT EXISTS idx_runs_started ON runs(started_at DESC);

CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    verdict TEXT NOT NULL,
    metrics TEXT NOT NULL DEFAULT '{}',
    actions TEXT NOT NULL DEFAULT '[]',
    priority INTEGER NOT NULL DEFAULT 50,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT,
    resolution TEXT
);
CREATE INDEX IF NOT EXISTS idx_cards_unresolved ON cards(created_at DESC) WHERE resolved_at IS NULL;

CREATE TABLE IF NOT EXISTS templates (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    goal_pattern TEXT NOT NULL,
    code TEXT NOT NULL,
    success_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

`cameleon/core/db.py` with `aiosqlite`. Read `DATABASE_PATH` from env via dotenv. **Every connection must run `PRAGMA foreign_keys = ON;`**. JSON-typed fields serialized via `model_dump(mode="json")` + `json.dumps`. Functions: `get_conn()`, `init_db()`, `save_run()`, `load_run()`, `save_card()`, `list_unresolved_cards()` (priority DESC, created_at DESC, resolved_at IS NULL), `resolve_card()`.

`tests/conftest.py`: separate test DB `/workspaces/cameleon/test_cameleon.db`, set env before import, session fixture inits + deletes file at start/end, per-test fixture truncates the 3 tables.

`tests/test_db.py` — exactly 5 tests:
1. `init_db()` twice → no error.
2. Save Run+1 StageResult, load by id, final_status + stage match.
3. Save Card on saved Run → unresolved list len 1 → resolve → len 0.
4. 3 Runs (pending/deployed/failed) → GROUP BY returns 3 rows count 1.
5. Save Run+Card, `DELETE FROM runs WHERE id=?`, unresolved list len 0 (cascade — needs PRAGMA).

**TEST GATE S1.3:** `pytest tests/test_db.py -v` → 5 passed. → STEP REPORT.

### S1.4 — LLM wrapper (llm.py)

`cameleon/core/llm.py`: `get_client()` singleton `AsyncAnthropic`; `ask(prompt, system="", model="claude-sonnet-4-5", max_tokens=2000) -> str`; `ask_json(prompt, schema, system="", model="claude-sonnet-4-5") -> BaseModel` (inject schema into system, strip ``` fences, retry once, raise ValueError after 2nd fail).

`tests/test_llm.py`: module-level skip if no `ANTHROPIC_API_KEY`. 3 tests: `ask` returns text containing "OK"; `ask_json` with a `Color(name,hex)` returns valid instance; `ask_json` on impossible prompt raises ValueError.

**TEST GATE S1.4:** `pytest tests/test_llm.py -v` → 3 passed OR 3 skipped (both acceptable). → STEP REPORT.

### S1.5 — Tool registry (registry.py + examples)

`cameleon/core/registry.py`: `@tool(category="misc")` decorator filling a `Tool` dataclass (name, description=first docstring line, func, category, signature via inspect); `get_tool`, `list_tools(category=None)`, `tool_manifest(names)`.

`tools/examples.py`: 3 tools — `add(a,b)`, `upper(s)`, `estimate_resale_margin(buy_price, sell_price, fees_pct=12.0)`.

`cameleon/__init__.py`: `import tools.examples  # noqa: F401`.

`tests/test_registry.py` — exactly 5 tests: 3 tools registered; `get_tool` hit/miss; `list_tools("math")` len 1; `tool_manifest(["add","upper"])` contains both; `get_tool("add").func(2,3)==5`.

**TEST GATE S1.5:** `pytest tests/test_registry.py -v` → 5 passed. → STEP REPORT.

### S1.6 — External gate D3 (external.py)

`cameleon/core/external.py`: ONE async function
```python
async def external_call(kind: str, fn, *args, meta: dict | None = None, **kwargs):
    """Single gate for every out-of-process call (LLM, future APIs).
    Logs: kind, elapsed_ms, ok/err. Returns fn's result. Re-raises on error after logging."""
```
Use `time.perf_counter`. Log via `rich`. Keep an in-memory list `CALL_LOG: list[dict]` (timestamp, kind, elapsed_ms, ok, error) — this is the seed the future Optimizer reads.

`tests/test_external.py` — exactly 4 tests:
1. `external_call("test", lambda: 42)` returns 42, CALL_LOG grows by 1, entry ok=True.
2. Async fn supported: `external_call("test", async_fn)` awaits and returns.
3. On exception: re-raises, CALL_LOG entry ok=False with error string.
4. `elapsed_ms` present and >= 0 on every entry.

**TEST GATE S1.6:** `pytest tests/test_external.py -v` → 4 passed. → STEP REPORT.

### S1.7 — Abstract Runner D2 (runner.py)

`cameleon/core/runner.py`:
```python
from typing import Protocol
from pydantic import BaseModel

class RunResult(BaseModel):
    ok: bool
    output: str = ""
    error: str = ""
    elapsed_ms: int = 0

class Runner(Protocol):
    async def run(self, code: str, context: dict) -> RunResult: ...

class PythonRunner:
    """L1: eval/exec in a restricted local namespace.
    # TODO L2: replace with sandboxed subprocess / container."""
    async def run(self, code: str, context: dict) -> RunResult: ...
```
`PythonRunner.run`: exec `code` with `context` as locals in try/except, capture stdout via `contextlib.redirect_stdout`, time it, return `RunResult`. NEVER let an exception escape — always return `RunResult(ok=False, error=...)`.

`tests/test_runner.py` — exactly 4 tests:
1. `PythonRunner().run("result = 2+3", {})` → ok True, context picks up result OR output captured.
2. Broken code `"1/0"` → ok False, error contains "ZeroDivision", no exception raised.
3. `print("hi")` → output contains "hi".
4. `PythonRunner` satisfies `Runner` protocol (`isinstance` via `runtime_checkable` or a structural check).

**TEST GATE S1.7:** `pytest tests/test_runner.py -v` → 4 passed. → STEP REPORT.

### S1.8 — Session 1 close

```bash
cd /workspaces/cameleon && source .venv/bin/activate && pytest -v
```
Expect ~27 passed (6+5+3+5+4+4; llm 3 may skip). If green: `git add . && git commit -m "Session 1 — foundation + D1/D2/D3"`.
→ **SESSION 1 REPORT**.

---

# SESSION 2 — STUBS, ORCHESTRATOR, CLI, D4/D5 SCAFFOLD

Goal: 12 stage stubs, orchestrator walking all 12, `cameleon run` CLI, config_versions table (D4), Optimize package skeleton (D5). End: `cameleon run "test"` → 12 green checks, Run saved.

### S2.1 — 12 stage stubs
Create `cameleon/stages/__init__.py` + `_01_intake.py` … `_12_watchdog.py`. Each: `async def run(state: dict) -> dict: return state`. Plus `tests/test_stages_import.py`: all 12 import and are callable. **GATE:** import test passes. → STEP REPORT.

### S2.2 — Orchestrator
`cameleon/orchestrator.py`: `STAGES` list of (name, module) in order; `async def run_task(task: TaskSpec) -> Run` — saves Run(running), walks stages, each wrapped in try/except + timing → StageResult, on exception sets failed + saves + returns early, else deployed + artifact = state.get("deploy",{}). `tests/test_orchestrator.py`: 4 tests — happy path 12 pass + final_status deployed; Run persisted+loadable; empty-goal still completes 12 stubs (stubs don't validate yet); stage list length is 12. **GATE:** 4 passed. → STEP REPORT.

### S2.3 — CLI
`cameleon/cli.py` with typer: `cameleon run "<goal>"` → init_db + run_task, rich output of stage checkmarks. Wire `[project.scripts]`. `tests/test_cli.py`: invoke via `typer.testing.CliRunner`, assert exit 0 and "deployed" in output for `run "add 2 and 3"`. **GATE:** test passes + manual `cameleon run "test"` shows 12 checks. → STEP REPORT.

### S2.4 — D4 config_versions
Add migration `002_config.sql`: table `config_versions(id TEXT PK, ts TEXT, change_summary TEXT, triggered_by TEXT, routing_state TEXT, pinned INTEGER DEFAULT 0)`. db.py: `save_config_snapshot()`, `list_config_snapshots(limit=5)` (pinned excluded from the rolling-5, returned separately), `restore_config_snapshot(id)`, prune to 5 newest unpinned. `tests/test_config_versions.py`: 4 tests — save+list; rolling prune keeps 5 newest unpinned; pinned survives prune; restore returns the stored routing_state. **GATE:** 4 passed. → STEP REPORT.

### S2.5 — D5 Optimize skeleton
`cameleon/optimize/__init__.py`, `optimize/router.py` (stub: `route(task)->"claude-sonnet-4-5"` constant for now), `optimize/observer.py` (stub: reads `external.CALL_LOG`, returns summary dict), `optimize/proposals.py` (stub: returns `[]`). `tests/test_optimize_skeleton.py`: 3 tests — router returns the default string; observer summarizes an empty/seeded CALL_LOG; proposals returns a list. **GATE:** 3 passed. → STEP REPORT.

### S2.6 — Session 2 close
`pytest -v` full suite green. Commit `Session 2 — pipeline skeleton + D4/D5`. → **SESSION 2 REPORT**.

---

# SESSION 3 — STAGES 1-6 AT L1 (THE BUILD HALF)

One step per stage. Each: implement L1 per spec, write its test file, gate, report.

- **S3.1 Intake** — strip goal; raise ValueError if empty; record `state["intake"]={"normalized_goal","input_keys","domain"}`. Test: empty raises; normal trims; domain carried.
- **S3.2 Roadmap** — `ask()` goal→checklist string into `state["roadmap"]`. Test: non-empty string (skip if no API key).
- **S3.3 DryRun** — hardcode `{"steps":5,"cost_eur":0.02,"seconds":30}`; compare to `task.budget`; set `state["dryrun"]["status"]` pass/fail. Test: within budget pass; tiny budget fail.
- **S3.4 Toolkit** — return ALL registry tool names into `state["toolkit"]`. Test: length == registry length.
- **S3.5 Bridge** — `ask()` for a one-line python expression using the goal; store `state["bridge"]["code"]`. Test: code field non-empty (skip if no key).
- **S3.6 DevSandbox** — run `state["bridge"]["code"]` via `PythonRunner` (D2!); store `state["sandbox"]` = RunResult dump. Test: good code ok True; bad code ok False no crash.

Each step: **GATE** = its `pytest tests/test_stage_0N_*.py -v` green → STEP REPORT.
End: **S3.7** full `pytest -v`, commit `Session 3 — stages 1-6 L1`, → SESSION 3 REPORT.

---

# SESSION 4 — STAGES 7-12 AT L1 (THE SHIP HALF)

- **S4.1 Review** — sandbox ok? → status pass else fail; store `state["review"]`. Test both branches.
- **S4.2 Staging** — re-run sandbox code via PythonRunner; same pass/fail. Test: re-runs, matches.
- **S4.3 Harden** — regex-scan code for `os.system`, `subprocess`, `eval(`, `__import__`, `open(`; `state["harden"]["flags"]`. Test: clean passes, `os.system` flagged.
- **S4.4 Approval** — auto-grant if review pass AND harden clean; `state["approval"]["granted"]`. Test both conditions.
- **S4.5 Deploy** — set `state["deploy"]={"deployed_at": iso}`. Test: timestamp present.
- **S4.6 Watchdog** — `state["watchdog"]={"healthy":True,"checked_at":iso}`. Test: record present.

Each step: **GATE** green → STEP REPORT.
End: **S4.7** `cameleon run "add 2 and 3"` → all 12 real L1, final_status deployed. Commit `Session 4 — stages 7-12 L1`. → SESSION 4 REPORT.

---

# SESSION 5 — REAL-TASK PROOF + FIRST FRICTION

- **S5.1** Add tool `score_espresso_deal(brand, model, asking_price, condition)->dict` to examples.py + test it directly.
- **S5.2** Run `cameleon run "Should I buy a Rocket Appartamento in very good condition for 450 EUR?"`. Expect Bridge L1 to likely FAIL to pick the tool. Capture the failed Run from DB. → STEP REPORT (this "failure" is expected and is the deliverable).
- **S5.3** Improve Bridge prompt so it is told the available tools via `tool_manifest()` and must call one. Re-run until the espresso task completes 12 stages with a BUY/SKIP verdict in the artifact. Test: a new `tests/test_espresso_e2e.py` asserting final_status deployed and artifact contains a verdict (skip if no API key).
- **S5.4** Write `LESSONS.md` documenting what broke and why (first real Cameleon lesson). Commit `Session 5 — first real task`. → SESSION 5 REPORT.

---

# SESSION 6 — VISIBILITY + HARDLINE CLOSE

- **S6.1** `cameleon/dashboard.py` (FastAPI): `/` shows 12 stage boxes (CSS class `L1`), recent runs table from DB. Test: `TestClient` GET / returns 200 and contains "CAMELEON" and 12 stage names.
- **S6.2** Add `cameleon recent` CLI command: rich table of last 10 runs. Test: CliRunner exit 0.
- **S6.3** Full reset smoke: fresh venv, `pip install -e .`, `pytest -v` all green, `cameleon run "add 2 and 3"` 12 checks, `cameleon run "<espresso>"` deployed, dashboard returns 200.
- **S6.4** Write `NEXT.md`: every stage's current maturity (all L1), the 5 forward decisions status (D1-D3 done, D4-D5 scaffolded), and the recommended first L2 upgrade. Commit `Session 6 — Cameleon MVP complete, all stages L1`.
→ **SESSION 6 REPORT** + final line: "CAMELEON MVP COMPLETE. {N} tests green. Ready for L2 upgrades."

---

## 5 · TROUBLESHOOTING (known traps)

- `asyncio.run() ... running event loop` → use pytest-asyncio + `asyncio_mode=auto` (already set); never call asyncio.run in tests.
- `anthropic.APIConnectionError` → STEP ERROR, ask Mike to check `.env` key.
- SQLite cascade not deleting → missing `PRAGMA foreign_keys = ON` on the connection.
- Tests pass alone, fail together → conftest truncate fixture missing/wrong.
- Model 404 → STEP ERROR asking Mike for current model name; do not guess.
- Any package not in §2 needed → STEP ERROR; do not pip install silently.

## 6 · SESSION-START RITUAL (every session)

```bash
cd /workspaces/cameleon
source .venv/bin/activate
git log --oneline | head -3
pytest -v | tail -5
```
Confirm last session's state is green BEFORE starting new work. If not green → SESSION ERROR, stop, tell Mike.

---

**END OF ROADMAP. Begin at S1.1 only when Mike says go. One step. Then stop and report.**
